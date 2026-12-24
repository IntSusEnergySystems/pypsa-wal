#!/bin/bash
# SPDX-License-Identifier: MIT
###############################################################################
# nic5.sh  -  Run the PyPSA-Wal optimisation on the NIC5/CECI cluster
#
# Strategy: heavy LP solving runs on NIC5 (hmem + Gurobi), everything else
# stays local. Un-solved networks are prepared locally, transferred to the
# cluster, the myopic solve chain runs there, and solved networks are pulled
# back for post-processing.
#
# The default run (config, scenario, run prefix) is set in cluster/config.sh --
# currently config/config.walloon.yaml with ONLY scen_demande_haute
# (results under results/walloon/scen_demande_haute/). Temporal resolution
# is a config key (clustering.temporal.resolution_sector) -- there is no
# sector_opts resolution switch like in pypsa-eur_negawatt. Solves run on NIC5
# `hmem`.
#
#   ./cluster/nic5.sh setup       # one-time: install env on the cluster
#   ./cluster/nic5.sh run         # full test: prepare+push+solve+wait+pull+postprocess
#
# or step by step:
#   ./cluster/nic5.sh prepare     # LOCAL: build un-solved solve inputs
#   ./cluster/nic5.sh prepare-remote  # NIC6: same targets, built on a compute node (one Slurm job)
#   ./cluster/nic5.sh push        # rsync code + inputs to the cluster
#   ./cluster/nic5.sh solve       # submit solve chain on Slurm
#   ./cluster/nic5.sh status      # squeue + tail logs
#   ./cluster/nic5.sh wait        # block until jobs finish
#   ./cluster/nic5.sh pull        # rsync solved results back
#   ./cluster/nic5.sh postprocess # LOCAL: touch solve outputs, rebuild summaries
#   ./cluster/nic5.sh extract     # LOCAL: build + stage the Explorer CSVs
#   ./cluster/nic5.sh upload      # publish results/ to Intervectoriel S3 (test/)
#   ./cluster/nic5.sh publish     # extract + upload (Explorer needs both)
#
# config/config.walloon.yaml always runs in scenario mode (run.prefix +
# run.scenarios), driven by RUN_PREFIX / EXPLORER_SCENARIOS in cluster/config.sh;
# `extract`, `upload` and `publish` then loop over EXPLORER_SCENARIOS.
###############################################################################
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/.." && pwd)"
# shellcheck source=config.sh
source "$HERE/config.sh"
# EDIT (2026-08-14): RDIR-aware path helper. With RUN_PREFIX=walloon and
# RUN_NAME=scen_demande_haute this yields "walloon/scen_demande_haute",
# so prepare/solve/pull/postprocess all point inside the scenario tree.
# Empty RUN_PREFIX (a config with no run.prefix) reduces to plain RUN_NAME.
# One "<prefix>/<scenario>" per scenario in RUN_NAME (which may be a list).
run_dirs() {
    local scen
    for scen in $RUN_NAME; do
        echo "${RUN_PREFIX:+${RUN_PREFIX}/}${scen}"
    done
}
# First scenario only — for messages and the single-tree log paths. Every
# target/verification helper loops over run_dirs() instead.
RUN_DIR_REL="${RUN_PREFIX:+${RUN_PREFIX}/}${RUN_NAME_FIRST}"
# One record per cluster, so a batch split between NIC5 and NIC6 can `wait` /
# `status` on each without one `solve` erasing the other's orchestrator pid.
JOBFILE="$HERE/.last_jobs_${REMOTE}"
mkdir -p "$HERE/logs"

msg()  { printf '\033[1;34m[nic5]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[nic5] WARNING:\033[0m %s\n' "$*"; }
die()  { printf '\033[1;31m[nic5] ERROR:\033[0m %s\n' "$*" >&2; exit 1; }

# shellcheck disable=SC2086
rssh() { ssh $SSH_OPTS "$REMOTE" "$@"; }
# shellcheck disable=SC2086
rssync() { rsync -e "ssh $SSH_OPTS" "$@"; }

snakemake_local() {
    # $CONFIGFILE is unquoted on purpose: it may name several files in
    # snakemake's `--configfile A B` order (see cluster/config.sh). With the
    # single default value this is identical to the quoted form.
    # shellcheck disable=SC2086
    ( cd "$REPO" && $LOCAL_RUN snakemake --configfile $CONFIGFILE "$@" )
}

cluster_cpus() {
    awk '/^solving:/{s=1} s && /^  cpus:/{print $NF; exit}' "$REPO/$CLUSTER_CONFIG"
}

network_basename() {
    echo "base_s_${CLUSTERS}_${OPTS}_${SECTOR_OPTS}"
}

solved_targets() {
    local y base d
    base=$(network_basename)
    for d in $(run_dirs); do
        for y in $HORIZONS; do
            echo "results/${d}/networks/${base}_${y}.nc"
        done
    done
}

brownfield_targets() {
    local y base d
    base=$(network_basename)
    for d in $(run_dirs); do
        for y in $HORIZONS; do
            echo "resources/${d}/networks/${base}_${y}_brownfield.nc"
        done
    done
}

prepare_targets() {
    local y first base d
    first=$(echo "$HORIZONS" | awk '{print $1}')
    base=$(network_basename)
    for d in $(run_dirs); do
        echo "resources/${d}/networks/${base}_${first}_brownfield.nc"
        for y in $HORIZONS; do
            [ "$y" = "$first" ] && continue
            echo "resources/${d}/networks/${base}_${y}.nc"
        done
    done
}

postprocess_targets() {
    local d
    for d in $(run_dirs); do
    echo "results/${d}/csvs/costs.csv"
    echo "results/${d}/graphs/costs.svg"
    echo "results/${d}/csvs/cumulative_costs.csv"
    # TIMES Sankey pages into results/<run>/html/ (rule build_times_sankey).
    # The index is a sufficient sentinel: all pages and the index are one job,
    # and the index is written last. Set TIMES_SANKEY=0 when the config has
    # sector.times_sankey disabled -- the rule then does not exist and Snakemake
    # aborts with "no rule to produce target".
    if [ "${TIMES_SANKEY:-1}" = "1" ]; then
        echo "results/${d}/html/times/times_sankey_index.html"
    fi
    # pypsa2html + hub + rsync of html/ to pypsa.squoilin.eu.
    # Set HTML_PUBLISH=0 (or PYPSA2HTML=0) when the corresponding rule is not
    # defined, otherwise Snakemake aborts with "no rule to produce target".
    if [ "${PYPSA2HTML:-1}" = "1" ]; then
        echo "results/${d}/html/pypsa/index.html"
    fi
    if [ "${TIMES_SANKEY:-1}" = "1" ] || [ "${PYPSA2HTML:-1}" = "1" ]; then
        echo "results/${d}/html/index.html"
    fi
    if [ "${HTML_PUBLISH:-1}" = "1" ]; then
        echo "results/${d}/logs/html_published.url"
    fi
    done
    # Comparison report of the runs (pypsa2html, rule generate_html_comparison),
    # built from their html/pypsa/summary.json -- no network is loaded. Opt-in
    # with COMPARE=1 once the whole batch is solved: its inputs are every run's
    # report, so a partial batch would make Snakemake build the missing ones.
    # The runs are `pypsa2html: compare:` in the workflow config, else run.name.
    if [ "${COMPARE:-0}" = "1" ] && [ "${PYPSA2HTML:-1}" = "1" ]; then
        echo "results/${RUN_PREFIX:+${RUN_PREFIX}/}compare/index.html"
    fi
}

verify_run_success() {
    local y t ok=0 base log d scen
    base=$(network_basename)
    log="$HERE/logs/orchestrate.log"
    msg "Verifying run for: $RUN_NAME"
    if [ -f "$log" ] && grep -qE 'steps \(100%\) done|Complete log' "$log"; then
        msg "  cluster orchestrator: OK ($log)"
    else
        warn "  cluster orchestrator: CHECK $log"
        ok=1
    fi
    for d in $(run_dirs); do
      scen="${d##*/}"
      msg "  --- $scen ---"
      for y in $HORIZONS; do
        t="results/${d}/networks/${base}_${y}.nc"
        if [ -f "$REPO/$t" ]; then
            msg "  solved network $y: OK ($(du -h "$REPO/$t" | awk '{print $1}'))"
        else
            warn "  solved network $y: MISSING ($t)"
            ok=1
        fi
        t="results/${d}/logs/${base}_${y}_solver.log"
        if [ -f "$REPO/$t" ] && grep -q 'Optimal objective' "$REPO/$t"; then
            msg "  solver log $y: OK (optimal)"
        elif [ -f "$REPO/$t" ]; then
            warn "  solver log $y: CHECK $t (no 'Optimal objective' line)"
            ok=1
        else
            warn "  solver log $y: MISSING ($t)"
            ok=1
        fi
      done
    done
    log="$HERE/logs/postprocess.log"
    if [ -f "$log" ] && grep -qE 'steps \(100%\) done|Nothing to be done|Complete log' "$log"; then
        msg "  postprocess: OK ($log)"
    else
        warn "  postprocess: not completed — run: $0 postprocess"
        ok=1
    fi
    return "$ok"
}

sync_brownfield_mtimestamps() {
    local y base bf sol d
    base=$(network_basename)
    for d in $(run_dirs); do
      for y in $HORIZONS; do
        bf="resources/${d}/networks/${base}_${y}_brownfield.nc"
        sol="results/${d}/networks/${base}_${y}.nc"
        if [ -f "$REPO/$bf" ] && [ -f "$REPO/$sol" ]; then
            touch -r "$REPO/$sol" "$REPO/$bf"
        fi
      done
    done
}

cmd_prepare() {
    local targets log dry_flag=""
    log="$HERE/logs/prepare.log"
    targets=$(prepare_targets | tr '\n' ' ')
    # DRY_RUN=1: list the jobs and stop. The job count is the check that the
    # shared weather resources are reused (no retrieve_*/build_renewable_profiles)
    # before an hour of preprocessing is committed.
    if [ "${DRY_RUN:-0}" = "1" ]; then
        dry_flag="-n"
        log="$HERE/logs/prepare_dryrun.log"
    fi
    msg "Preparing un-solved solve inputs locally ($LOCAL_CORES cores)${dry_flag:+ — DRY RUN}"
    msg "  config: $CONFIGFILE"
    msg "  targets: $targets"
    msg "  log: $log  (also: $REPO/.snakemake/log/ and $REPO/logs/${RUN_DIR_REL}/)"
    # --rerun-incomplete: resume jobs left incomplete by an aborted run
    # (e.g. disk-full crash) instead of failing on .snakemake/incomplete.
    # shellcheck disable=SC2086
    snakemake_local \
        --cores "$LOCAL_CORES" \
        --rerun-triggers mtime \
        --rerun-incomplete \
        --printshellcmds \
        $dry_flag \
        -- $targets 2>&1 | tee "$log"
    msg "Local preparation complete${dry_flag:+ (dry run: nothing was built)}."
}

# prepare-remote (2026-10-18): build the same targets as `prepare` ON THE CLUSTER, inside
# ONE Slurm job that runs Snakemake with local cores on a compute node (no per-rule
# submission: NIC6 refuses any job above 1 900 MB per core, and the preprocessing rules
# ask 1 core with up to 16 GB). Meant for NIC6, whose compute nodes have internet
# (checked 18 Oct: data.pypsa.org and zenodo.org answer from nic6-w012), so even
# retrieve_* rules and a missing cutout can run there; NIC5 compute nodes have none.
# The office computer then does nothing heavy before the solve. Prerequisite: the
# code, config and .vd are on the cluster (`push`, or a BeeGFS clone of a pushed
# directory). Cutouts are never pushed: fetch them on the cluster first (see
# run_from_office_computer.md §3c). PREP_CPUS (32) x 1 900 MB is the memory;
# PREP_RUNTIME in minutes (180). DRY_RUN=1 plans on the login node and stops.
# PREP_WAIT=1 blocks until the job ends (sbatch --wait).
cmd_prepare_remote() {
    local targets cpus mem smk_mem job wait_flag=""
    targets=$(prepare_targets | tr '\n' ' ')
    cpus="${PREP_CPUS:-32}"
    mem="${PREP_MEM_MB:-$((cpus * 1900))}"
    smk_mem=$((mem - 4000))
    if [ "${DRY_RUN:-0}" = "1" ]; then
        msg "Dry run of the prepare targets on $REMOTE:$REMOTE_DIR (login node, planning only)"
        rssh "cd '$REMOTE_DIR' && $REMOTE_ENV && snakemake -n --configfile $CONFIGFILE --rerun-triggers mtime -- $targets" \
            2>&1 | tee "$HERE/logs/prepare_remote_dryrun.log" | sed -n '/^Job stats/,/^total/p' | head -80
        return
    fi
    [ "${PREP_WAIT:-0}" = "1" ] && wait_flag="--wait"
    msg "Submitting the prepare as one Slurm job on $REMOTE ($cpus cores, $mem MB, ${PREP_RUNTIME:-180} min)"
    msg "  config: $CONFIGFILE"
    msg "  targets: $targets"
    rssh "cd '$REMOTE_DIR' && mkdir -p cluster/logs && cat > cluster/logs/prepare_remote.sh" <<JOB
#!/bin/bash
cd '$REMOTE_DIR'
$REMOTE_ENV
echo "prepare-remote on \$(hostname), \$SLURM_CPUS_PER_TASK cores, started \$(date -Is)"
snakemake --configfile $CONFIGFILE --cores \$SLURM_CPUS_PER_TASK --resources mem_mb=$smk_mem \\
    --rerun-triggers mtime --rerun-incomplete --printshellcmds -- $targets
rc=\$?
echo "PREPARE_REMOTE_EXIT=\$rc \$(date -Is)"
exit \$rc
JOB
    job=$(rssh "cd '$REMOTE_DIR' && sbatch --parsable $wait_flag --account=$SLURM_ACCOUNT --partition=$SOLVE_PARTITION \
        --cpus-per-task=$cpus --mem=$mem --time=${PREP_RUNTIME:-180} --job-name=prepare_${RUN_NAME_FIRST} \
        --output=cluster/logs/prepare_remote_%j.log cluster/logs/prepare_remote.sh")
    msg "  Slurm job ${job:-?}: log $REMOTE_DIR/cluster/logs/prepare_remote_${job}.log (ends with PREPARE_REMOTE_EXIT=0)"
    echo "prepare ${job:-unknown}" >> "$JOBFILE"
}

cmd_push() {
    msg "Syncing repo + inputs to ${REMOTE}:${REMOTE_DIR}"
    rssh "mkdir -p '$REMOTE_DIR'"
    # EDIT (2026-08-14): -L/--copy-links so the local storage redirections
    # (resources/<prefix>, data/bundle, data/osm -> /sylvain/mount) and any
    # symlinked inputs (e.g. data/walloon/*.vd) arrive as REAL files on the
    # cluster instead of dangling absolute symlinks.
    # `tmp` is excluded unconditionally, not via PUSH_EXCLUDES: it is local
    # scratch (leftover linopy *.lp dumps -- 9.4 GB on 2026-09-12) AND it is
    # the very directory REMOTE_ENV points the cluster's TMPDIR at, so pushing
    # it both wastes the uplink and litters a directory the solve writes to.
    #
    # $PUSH_EXCLUDES is unquoted on purpose so it word-splits into rsync
    # --include/--exclude flags (cluster/config.sh). -z: the tree is mostly
    # .nc/.csv, and the workstation uplink is the slow leg of the pipeline.
    # shellcheck disable=SC2086
    rssync -arLhz --skip-compress=nc/tif/gz/zip/7z/bz2/xz/png/jpg/parquet --no-g \
        --exclude '.git' --exclude '.pixi' \
        --exclude 'results' --exclude '__pycache__' --exclude '*.pyc' \
        --exclude 'cluster/logs' --exclude 'cutouts' --exclude 'data/cutout' \
        --exclude 'tmp' \
        $PUSH_EXCLUDES \
        "$REPO/" "${REMOTE}:${REMOTE_DIR}/"
    if [ -d "$REPO/.snakemake/metadata" ]; then
        rssh "mkdir -p '$REMOTE_DIR/.snakemake'"
        rssync -arh --no-g "$REPO/.snakemake/metadata" "${REMOTE}:${REMOTE_DIR}/.snakemake/"
    fi
    msg "Push complete."
}

# Keep Snakemake/Gurobi caches off $HOME — CÉCI home has a 200k-file quota and
# Miniforge alone exceeds it; scratch (BeeGFS) has ~100+ TB free and no such limit.
REMOTE_ENV='source $HOME/miniforge3/etc/profile.d/conda.sh && conda activate '"$ENV_NAME"' && unset PYTHONPATH && export GRB_LICENSE_FILE=$HOME/gurobi.lic && export XDG_CACHE_HOME='"$REMOTE_DIR"'/.cache && export TMPDIR='"$REMOTE_DIR"'/tmp && mkdir -p "$XDG_CACHE_HOME" "$TMPDIR"'
# SKIP_REMOTE_CHECKS=1: do not re-check cached downloads (data.pypsa.org, zenodo.org) while building
# the DAG; the files are in the cache. Zenodo answered 403 to NIC6 on 24 Dec 2026, which stops every
# Snakemake call, solves included. The variable must also reach the jobs, hence --envvars.
SKIP_ENVVAR=""
if [ "${SKIP_REMOTE_CHECKS:-0}" = "1" ]; then
    REMOTE_ENV="$REMOTE_ENV && export SNAKEMAKE_STORAGE_CACHED_HTTP_SKIP_REMOTE_CHECKS=1"
    SKIP_ENVVAR="SNAKEMAKE_STORAGE_CACHED_HTTP_SKIP_REMOTE_CHECKS"
fi

cmd_solve() {
    local solve_cpus targets log pidf pid
    solve_cpus=$(cluster_cpus)
    [ -n "$solve_cpus" ] || die "solving.cpus not set in $CLUSTER_CONFIG"
    : > "$JOBFILE"
    msg "Launching Slurm orchestrator on $REMOTE (partition=$SOLVE_PARTITION, cpus=$solve_cpus, overlay=$CLUSTER_CONFIG)"
    msg "  scratch caches: XDG_CACHE_HOME=$REMOTE_DIR/.cache  TMPDIR=$REMOTE_DIR/tmp"
    targets=$(solved_targets | tr '\n' ' ')
    log="cluster/logs/orchestrate.log"
    pidf="cluster/logs/orchestrate.pid"
    # EDIT (2026-08-14): dropped --runtime-source-cache-path. With it,
    # Snakemake provisions source files for ALL rules (including unused SEPIA
    # rules whose log paths contain an unbindable {run} wildcard) and aborts
    # with WildcardError in rules/postprocess.smk. The default source cache
    # already lands on scratch via XDG_CACHE_HOME=$REMOTE_DIR/.cache.
    # --configfile takes nargs="+". Two separate --configfile flags do not
    # merge: argparse keeps only the last flag, so `--configfile walloon.yaml
    # --configfile cluster/config_cluster.yaml` loads the overlay alone and
    # Snakemake dies with MissingRuleException (seen 2026-08-26). Put both
    # files on ONE flag; later files overwrite overlapping keys, so the
    # cluster mem/threads overlay must come second.
    # EDIT (2026-10-01): the solve rule sets its own runtime from
    # solving.runtime (48h in config.default.yaml), which beats
    # --default-resources, so SOLVE_RUNTIME never reached Slurm and every solve
    # asked for 2 days -- hard to backfill. --set-resources wins over the rule.
    # Same trap as --configfile: ONE --set-resources flag with every entry.
    # Written as three flags it kept only the last (add_brownfield), so the
    # solve's cpus_per_task and runtime were silently dropped.
    rssh "cd '$REMOTE_DIR' && $REMOTE_ENV && mkdir -p cluster/logs && \
        setsid bash -c \"snakemake --configfile $CONFIGFILE $CLUSTER_CONFIG \
            --executor slurm --jobs $MAX_SLURM_JOBS \
            --rerun-triggers mtime --rerun-incomplete --keep-going --printshellcmds \
            --envvars XDG_CACHE_HOME TMPDIR GRB_LICENSE_FILE $SKIP_ENVVAR \
            --default-resources slurm_partition=$SOLVE_PARTITION runtime=$SOLVE_RUNTIME mem_mb=$DEFAULT_MEM_MB slurm_account=$SLURM_ACCOUNT \
            --set-resources solve_sector_network_myopic:cpus_per_task=$solve_cpus \
                solve_sector_network_myopic:runtime=$SOLVE_RUNTIME \
                add_brownfield:cpus_per_task=$LIGHT_CPUS add_brownfield:runtime=$LIGHT_RUNTIME \
            --set-threads solve_sector_network_myopic=$solve_cpus \
            -- $targets </dev/null >'$log' 2>&1 & echo \\\$! >'$pidf'\" </dev/null >/dev/null 2>&1"
    sleep 2
    pid=$(rssh "cat '$REMOTE_DIR/$pidf' 2>/dev/null" | tr -d '[:space:]')
    echo "walloon ${pid:-unknown}" >> "$JOBFILE"
    msg "  orchestrator pid ${pid:-unknown} (log: $log)"
    msg "Track with: $0 status"
}

cmd_stop() {
    msg "Cancelling Slurm jobs and orchestrators on $REMOTE"
    rssh "scancel -u \$(whoami) 2>/dev/null; pkill -f 'bin/snakemake --configfile' 2>/dev/null || true"
    msg "Stop signalled."
}

status_job_usage() {
    rssh 'bash -s' <<'REMOTE'
set -uo pipefail
running=$(squeue --me -h -t RUNNING -o "%i|%N|%j|%C|%m" 2>/dev/null || true)
if [ -z "$running" ]; then
    echo "(no running Slurm jobs)"
    exit 0
fi
while IFS='|' read -r jobid node name alloc_cpus alloc_mem; do
    [ -n "$jobid" ] || continue
    echo "--- job $jobid on $node (alloc: ${alloc_cpus} CPUs, ${alloc_mem}) ---"
    short=${name:0:40}
    [ "$short" != "$name" ] && short="${short}..."
    echo "    name: $short"
done <<< "$running"
REMOTE
}

status_hmem_queue() {
    rssh "bash -s" "$SOLVE_PARTITION" <<'REMOTE'
set -uo pipefail
partition="${1:-hmem}"
echo "=== partition $partition (sinfo) ==="
sinfo -p "$partition" -o '%P %a %D %t %C %m' 2>/dev/null || { echo "(partition not found)"; exit 0; }
echo
echo "=== $partition jobs by state ==="
squeue -p "$partition" -h -o '%T' 2>/dev/null | sort | uniq -c | sort -rn || true
echo
echo "=== $partition jobs by user (running + pending) ==="
squeue -p "$partition" -h -t RUNNING,PENDING -o '%u' 2>/dev/null \
    | sort | uniq -c | sort -rn | head -10 || echo "(none)"
echo
running=$(squeue -p "$partition" -h -t RUNNING -o '%.10u %.18i %.10M %j' 2>/dev/null || true)
if [ -n "$running" ]; then
    echo "=== $partition running (all users) ==="
    echo "$running" | head -10
    [ "$(echo "$running" | wc -l)" -gt 10 ] && echo "... ($(echo "$running" | wc -l) total running)"
else
    echo "=== $partition running (all users) ==="
    echo "(none)"
fi
pending=$(squeue -p "$partition" -h -t PENDING -o '%.10u %.18i %.10M %R' 2>/dev/null || true)
if [ -n "$pending" ]; then
    echo
    echo "=== $partition pending (first 10) ==="
    echo "$pending" | head -10
    n_pending=$(echo "$pending" | wc -l)
    [ "$n_pending" -gt 10 ] && echo "... ($n_pending total pending)"
fi
REMOTE
}

cmd_status() {
    msg "Slurm queue on $REMOTE (squeue --me):"
    rssh "squeue --me --format='%.18i %.10P %.26j %.8T %.10M %R'" 2>/dev/null
    echo
    msg "Partition queue ($SOLVE_PARTITION):"
    status_hmem_queue
    echo
    msg "Live jobs:"
    status_job_usage
    [ -f "$JOBFILE" ] || return 0
    local _ job_pid
    while read -r _ job_pid; do
        echo
        msg "--- orchestrator (pid $job_pid) ---"
        # One ssh for the state and the log tail (was two).
        rssh "if kill -0 $job_pid 2>/dev/null; then echo '    state: RUNNING'; else echo '    state: finished'; fi; grep -vE 'Lmod|Try: |module\(s\)|Python/3.7.4' '$REMOTE_DIR/cluster/logs/orchestrate.log' 2>/dev/null | tail -n 12 || echo '(no log yet)'" < /dev/null
    done < "$JOBFILE"
}

cmd_wait() {
    [ -f "$JOBFILE" ] || die "no orchestrators recorded ($JOBFILE missing)"
    # CÉCI asked for far fewer ssh connections (3-4 Dec 2026): ONE ssh per poll
    # for all orchestrators, every WAIT_POLL seconds (default 600; a solve chain
    # is hours long, so 10 min of latency before `pull` costs nothing). Was one
    # ssh per orchestrator every 60 s.
    local poll="${WAIT_POLL:-600}" pids out alive
    pids=$(awk '$2 ~ /^[0-9]+$/ {printf "%s ", $2}' "$JOBFILE")
    [ -n "$pids" ] || die "no orchestrator pid in $JOBFILE"
    msg "Waiting for orchestrator(s) $pids on $REMOTE (one check every ${poll} s)..."
    while true; do
        if out=$(rssh "n=0; for p in $pids; do kill -0 \$p 2>/dev/null && n=\$((n+1)); done; echo ALIVE=\$n" < /dev/null 2>/dev/null) \
           && [[ "$out" == *ALIVE=* ]]; then
            alive=${out##*ALIVE=}
            [ "$alive" = 0 ] && break
        else
            alive="?"   # ssh failed (VPN blip, busy login node): never read as "finished"
        fi
        printf '\r[nic5] %s orchestrator(s) still running... %s' "$alive" "$(date +%H:%M:%S)"
        sleep "$poll"
    done
    printf '\n'
    local log="$REMOTE_DIR/cluster/logs/orchestrate.log" verdict
    verdict=$(rssh "if grep -qE 'steps \(100%\) done' '$log'; then echo OK; elif grep -q 'WorkflowError' '$log'; then echo FAILED; elif grep -qE 'Nothing to be done|Complete log' '$log'; then echo OK; else echo CHECK; fi" < /dev/null 2>/dev/null | tail -n 1)
    case "$verdict" in
        OK)     msg "Orchestrator: OK";;
        FAILED) warn "Orchestrator: FAILED (cluster/logs/orchestrate.log)";;
        *)      warn "Orchestrator: CHECK LOG (cluster/logs/orchestrate.log) — may have errors";;
    esac
}

cmd_pull() {
    msg "Pulling results + logs from cluster"
    mkdir -p "$REPO/results" "$HERE/logs"
    # -K/--keep-dirlinks: results/ (or a scenario dir inside it) is often a
    # symlink onto a bigger disk. Without it rsync sees a real directory in the
    # source, deletes the local symlink and writes the networks onto the small
    # disk instead.
    # Deliberately NOT -z. What comes back is almost entirely solved networks
    # (229-363 MB each, ~1.3 GB per scenario at 1h resolution), and netCDF4
    # already stores them zlib-compressed: a measured sample gzips to 97.6 % of
    # its size, so -z would burn CPU on both ends for ~2 %.
    # One tree per scenario of RUN_NAME, not the whole remote results/: on
    # 2026-10-01 the full mirror would have brought back a 920 MB remote
    # `_archive` onto the office root disk and overwritten a local
    # scenario that was not part of the batch (2026-09-30 log, I6).
    local d
    for d in $(run_dirs); do
        mkdir -p "$REPO/results/${d}"
        rssync -arhK --no-g --info=progress2 \
            "${REMOTE}:${REMOTE_DIR}/results/${d}/" "$REPO/results/${d}/" \
            || msg "(no results/${d} yet)"
    done
    rssync -arhK --no-g \
        "${REMOTE}:${REMOTE_DIR}/cluster/logs/" "$HERE/logs/" || true
    msg "Pull complete. Solved networks are in results/${RUN_DIR_REL}/networks/."
}

cmd_postprocess() {
    local touch_targets targets log
    warn "postprocess runs LOCALLY after pull."
    warn "Step 1 uses Snakemake --touch on solved networks only (does NOT re-run Gurobi)."
    # Stamp the remote HTML folder with the same date as S3 (config.sh sets
    # HTML_PUBLISH_DATE from UPLOAD_DATE; keep that if postprocess is invoked
    # after a caller already exported a stamp).
    export HTML_PUBLISH_DATE="${HTML_PUBLISH_DATE:-$UPLOAD_DATE}"
    local t
    for t in $(solved_targets); do
        [ -f "$REPO/$t" ] || die "missing $t — run './cluster/nic5.sh pull' (and solve) first"
    done
    sync_brownfield_mtimestamps
    touch_targets=$(solved_targets | tr '\n' ' ')
    targets=$(postprocess_targets | tr '\n' ' ')
    log="$HERE/logs/postprocess.log"

    msg "Touching solved networks (Snakemake --touch)"
    snakemake_local \
        --cores 1 \
        --rerun-triggers mtime \
        --touch \
        -- $touch_targets 2>&1 | tee "$log"

    msg "Running summary plots and CSVs"
    snakemake_local \
        --cores "$LOCAL_CORES" \
        --rerun-triggers mtime \
        --printshellcmds \
        -- $targets 2>&1 | tee -a "$log"

    # Calibrated network costs (docs/network-costs-review-20260928.md §7-§8).
    # Not Snakemake rules, so a batch used to get them only where someone
    # remembered to run them by hand -- and the cost chart then silently fell
    # back to ClimAct's uncalibrated Distribution/Transport segments. Run before
    # the upload so the two CSVs travel with the tree. A failure is reported,
    # fatal if a CSV is missing (12 Oct 2026, review F10). NETWORK_COST_REPORT=0 skips.
    if [ "${NETWORK_COST_REPORT:-1}" = "1" ]; then
        local d f
        for d in $(run_dirs); do
            msg "Network cost report + TIMES bill harmonisation: results/${d}"
            # Plain Python, NOT $LOCAL_RUN: LOCAL_RUN may be a Snakemake-only wrapper
            # (smk_lowmem.sh), which turned these two calls into `snakemake ... network_cost_report.py`
            # and lost the CSVs silently for ten trees on 10-11 Oct 2026.
            (cd "$REPO" && $LOCAL_PYTHON scripts/walloon_scripts/network_cost_report.py "results/${d}" \
                && $LOCAL_PYTHON scripts/walloon_scripts/bill_harmonisation.py "results/${d}") 2>&1 | tee -a "$log" || true
            for f in network_costs_calibrated network_cost_segments bill_harmonisation; do
                [ -s "$REPO/results/${d}/csvs/${f}.csv" ] \
                    || die "network cost reporting left no results/${d}/csvs/${f}.csv (see $log); NETWORK_COST_REPORT=0 skips it"
            done
        done
    fi

    msg "Post-processing complete (log: $log)."
    cmd_upload_s3
}

cmd_upload_s3() {
    if [ "${AUTO_UPLOAD_S3:-1}" != "1" ]; then
        msg "AUTO_UPLOAD_S3!=1 — skipping S3 upload (run: $0 upload)"
        return 0
    fi
    # Checked here too (2026-09-30 log, I9): upload_s3.sh re-checks it, but a
    # skip that depends on the callee is one refactor away from an upload.
    if [ "${SKIP_S3_UPLOAD:-0}" = "1" ]; then
        msg "SKIP_S3_UPLOAD=1 — skipping S3 upload (run: $0 upload)"
        return 0
    fi
    msg "Publishing results to Intervectoriel S3 ($S3_ENV/)"
    bash "$HERE/upload_s3.sh" 2>&1 | tee -a "$HERE/logs/upload_s3.log"
}

cmd_upload() {
    # Single-run configs upload the one results/<RUN_NAME> tree; a multi-scenario
    # config (EXPLORER_SCENARIOS set) uploads one tree per scenario, since
    # upload_s3.sh handles exactly one results directory per invocation.
    if [ -z "${EXPLORER_SCENARIOS:-}" ]; then
        bash "$HERE/upload_s3.sh" "$@"
        return
    fi
    local scen label results_dir upload_id scenario_id
    while IFS=$'\t' read -r scen label results_dir upload_id scenario_id; do
        msg "Uploading scenario '$scen' → $scenario_id"
        RUN_NAME="${RUN_PREFIX:+${RUN_PREFIX}_}${scen}" \
        RESULTS_DIR="$REPO/$results_dir" \
        UPLOAD_ID="$upload_id" \
        SCENARIO_ID="$scenario_id" \
            bash "$HERE/upload_s3.sh" "$@"
    done < <(explorer_targets)
}

cmd_extract() {
    # Extraction loads every solved network in turn and has been OOM-killed
    # mid-run, which leaves a half-written Explorer CSV set that looks valid.
    # Both guards below are what actually saved the last two attempts.
    local swap_kb
    swap_kb=$(awk '/^SwapTotal:/{print $2}' /proc/meminfo 2>/dev/null || echo 0)
    if [ "${swap_kb:-0}" -lt 1048576 ] && [ "${NIC5_ALLOW_NO_SWAP:-0}" != "1" ]; then
        die "swap is off (SwapTotal=${swap_kb} kB). Extraction peaks above RAM;
     enable swap first (sudo swapon -a) or set NIC5_ALLOW_NO_SWAP=1 to override."
    fi
    if pgrep -f 'review_run\.py' >/dev/null 2>&1; then
        die "review_run.py is running. It also holds several networks in memory;
     wait for it to finish, or the two together will exhaust RAM."
    fi
    bash "$HERE/extract_explorer.sh" "$@"
}

cmd_publish() {
    cmd_extract
    cmd_upload
}

cmd_setup() {
    msg "One-time cluster setup on $REMOTE"
    rssh "mkdir -p '$REMOTE_DIR/cluster' '$REMOTE_DIR/envs'"
    rssync -arh --no-g "$HERE/cluster_setup.sh" "${REMOTE}:${REMOTE_DIR}/cluster/cluster_setup.sh"
    rssync -arh --no-g "$REPO/envs/environment.yaml" "${REMOTE}:${REMOTE_DIR}/envs/environment.yaml"
    # times_pypsa must be importable on the cluster: Snakemake imports it while PLANNING the DAG
    # (rules/build_sector.smk, input function of build_wallon_demands), even though no job there
    # runs it. NIC5 has it as an editable install of a copy of TIMES_PyPSA; NIC6 had none and
    # `snakemake -n` died with ModuleNotFoundError (10 Oct 2026). Sources only: no .git, no .vd.
    if [ -d "$REPO/../TIMES_PyPSA" ]; then
        rssh "mkdir -p '$(dirname "$REMOTE_DIR")/TIMES_PyPSA'"
        rssync -arh --no-g --exclude .git --exclude '*.vd' --exclude '*.vdt' --exclude __pycache__ \
            "$REPO/../TIMES_PyPSA/" "${REMOTE}:$(dirname "$REMOTE_DIR")/TIMES_PyPSA/"
    fi
    # Exact package lock (NIC5 env, 2026-10-10): cluster_setup.sh builds from it when present.
    [ -r "$REPO/envs/pypsa-eur_nic5_explicit.txt" ] && \
        rssync -arh --no-g "$REPO/envs/pypsa-eur_nic5_explicit.txt" "${REMOTE}:${REMOTE_DIR}/envs/pypsa-eur_nic5_explicit.txt"
    rssh "GUROBI_MODULE='$GUROBI_MODULE' bash -l '$REMOTE_DIR/cluster/cluster_setup.sh'"
    msg "Setup finished."
}

cmd_run() {
    cmd_prepare
    cmd_push
    cmd_solve
    cmd_wait
    cmd_pull
    cmd_postprocess
    verify_run_success || warn "Run finished with verification warnings (see messages above)."
}

cmd_shell() { ssh $SSH_OPTS -t "$REMOTE" "cd '$REMOTE_DIR'; exec bash -l"; }

# Commands that reach the cluster need a multiplexed ssh (config.sh, require_mux).
case "${1:-}" in
    setup|prepare-remote|push|solve|stop|status|wait|pull|run|shell) require_mux || exit 1;;
esac

case "${1:-}" in
    setup)       shift; cmd_setup "$@";;
    prepare)     shift; cmd_prepare "$@";;
    prepare-remote) shift; cmd_prepare_remote "$@";;
    push)        shift; cmd_push "$@";;
    solve)       shift; cmd_solve "$@";;
    stop)        shift; cmd_stop "$@";;
    status)      shift; cmd_status "$@";;
    wait)        shift; cmd_wait "$@";;
    pull)        shift; cmd_pull "$@";;
    postprocess) shift; cmd_postprocess "$@";;
    extract)     shift; cmd_extract "$@";;
    upload)      shift; cmd_upload "$@";;
    publish)     shift; cmd_publish "$@";;
    run)         shift; cmd_run "$@";;
    shell)       shift; cmd_shell "$@";;
    *) cat <<EOF
Usage: $0 <command> [args...]
  setup         one-time: install conda env + Gurobi licence on the cluster
  prepare       LOCAL: build un-solved solve inputs (myopic chain)
  push          rsync code + inputs to the cluster (scratch)
  solve         submit the myopic solve chain on Slurm
  stop          cancel Slurm jobs and orchestrators on the cluster
  status        show queue and orchestrator logs
  wait          block until the submitted orchestrator finishes
  pull          rsync solved results back into ./results
  postprocess   LOCAL (after pull): --touch solve outputs, rebuild summaries/plots, upload S3
  extract       LOCAL: run the ClimAct extraction, stage Explorer CSVs + TIMES .vd
  upload        publish results/ to Intervectoriel S3 (test/ by default; see upload_s3.sh)
  publish       extract + upload (what the Wallonie Explorer needs to list a scenario)
  run           prepare + push + solve + wait + pull + postprocess (+ S3 upload)
  shell         open an interactive shell in the cluster repo

  Examples:
    $0 run
    $0 solve && $0 wait && $0 pull && $0 postprocess
    $0 extract --dry-run && $0 publish
EOF
       exit 1;;
esac
