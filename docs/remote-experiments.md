# 从 Mac 提交独立 Linux 实验

产品在 Mac 本机采集、转录、优化并控制本机 Agent。Linux 集群用于按需的
批量 ASR、Optimizer 评测、离线优化、GPU 推理及获得批准的训练。任务通过
现有 SSH 入口、Git 和集群调度工具运行。实验目录与日常开发 checkout 分开。

## 1. 准备 Linux 计算账户

用已获准的 SSH 别名连接。Linux 端需要 Git、Bash、tmux、Python 3.11–3.14
及可访问 GitHub 的网络。已有服务器 checkout 可复用，只需将第 2 节的
`repo` 指向现有路径。新账户可在自己的目录克隆。

~~~bash
mkdir -p "$HOME/src"
git clone https://github.com/Gavin-Meng/agent-walkie.git "$HOME/src/agent-walkie"
python3 --version
tmux -V
~~~

配置、数据说明、匿名结果和 SHA 可回到 Git。权重、环境、原始录音、原始日志、
内部路径和账号凭据保存在各自受控环境中。

## 2. 从 Mac 发一个可复跑的 CPU 任务

先把拟验证的提交推到获准的 GitHub 工作分支。在 Mac 的 Agent Walkie 仓库
根目录执行。将 `your-linux-ssh-alias` 换成已有的 SSH 别名。此例使用冻结的
60 条文本复跑确定性 Optimizer。无需模型、GPU 或运行中的 Walkie 服务，可用
来验证从 Git、SSH 到结果的交接。

~~~bash
walkie_ssh_host='your-linux-ssh-alias'
walkie_experiment_sha="$(git rev-parse HEAD)"
ssh "$walkie_ssh_host" bash -s -- "$walkie_experiment_sha" <<'REMOTE'
set -euo pipefail
umask 077
sha=$1
[[ "$sha" =~ ^[0-9a-f]{40}$ ]]
repo=${WALKIE_COMPUTE_REPO:-"$HOME/src/agent-walkie"}
runs=${WALKIE_COMPUTE_RUNS:-"$HOME/agent-walkie-runs"}
git -C "$repo" fetch --quiet origin
test -n "$(git -C "$repo" for-each-ref --contains "$sha" \
  --format='%(refname)' refs/remotes/origin)"

mkdir -p "$runs"
job="$(mktemp -d "$runs/walkie-${sha:0:12}.XXXXXXXX")"
git -C "$repo" worktree add --quiet --detach "$job/source" "$sha"
name=${job##*/}
name=${name//./-}

cat > "$job/run.sh" <<'JOB'
set -euo pipefail
job="$(cd "$(dirname "$0")" && pwd -P)"
exec > "$job/run.log" 2>&1
trap 'rc=$?; printf "%s\n" "$rc" > "$job/exit-code"; exit "$rc"' EXIT
export CUDA_VISIBLE_DEVICES=''
cd "$job/source"
date -u
python3 --version
python3 -c 'import sys; sys.exit(not (3, 11) <= sys.version_info[:2] < (3, 15))'
git rev-parse HEAD
sha256sum benchmark/optimizer_final_holdout.jsonl
PYTHONPATH=. python3 -B benchmark/optimizer_eval.py \
  --cases benchmark/optimizer_final_holdout.jsonl local \
  --output "$job/optimizer.json"
JOB

tmux new-session -d -s "$name" bash "$job/run.sh"
printf 'node=%s\nsession=%s\nlog=%s/run.log\noutput=%s/optimizer.json\n' \
  "$(hostname)" "$name" "$job" "$job"
REMOTE
~~~

回显包含节点、tmux 会话、日志和结果路径。长任务通知中保留这些位置。用
`tmux attach -t <会话名>` 或 `tail -f <日志路径>` 看进度。结束后读取同目录的
`exit-code` 和 `optimizer.json`，短任务结束后 tmux 会话会自行关闭。
另开一个分支或安排复跑时，使用新的 SHA 和工作目录。

第 2 节的服务器脚本已在 Linux 验证 Git 获取、独立工作树、tmux、退出码和
60 个逐样本结果。Mac 经 SSH 到指定节点的网络和账号接入仍需在目标机确认。
[Linux 启动回执](evidence/remote-launch-smoke.json)

## 3. 按需跑 ASR 或 GPU 实验

- **批量 ASR** 使用原 [ASR 对照命令与固定数据](../benchmark/README.md#product-experience-study)。
  模型、FFmpeg、PyArrow 在 Linux 的独立实验环境准备。当前对照脚本使用 CPU。
  GPU 转录需要选择具备对应 provider 的实验 runner，并单独验证其输入与输出。
- **GPU 推理或离线优化** 首先取得符合当前实验室调度规范的分配。通过现有调度器
  或实验室流程选设备。在作业 shell 内使用已分配的 `CUDA_VISIBLE_DEVICES`。
  用 `nvidia-smi` 只读记录设备、驱动和显存状态。空闲显存只供观测，分配以调度
  结果为准。[NVIDIA 环境变量说明](https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/environment-variables.html)
- **GEPA、MIPROv2、SFT、GRPO** 在独立实验目录使用单独的依赖、数据、模型版本
  和配置。现有 Optimizer 独立集保留为对照，记录任务覆盖、已有正确内容破坏和
  延迟，再决定是否将收益带回产品。

已有支持 CUDA 的 `llama-server` 和批准的模型时，可复用现有模型对照评分器。
在作业分配内的 tmux 窗格运行。设置 `WALKIE_EXPERIMENT_PORT` 为节点空闲端口、
`WALKIE_GGUF` 为已核对许可证、版本和 SHA 的本地文件，
`WALKIE_GPU_LAYERS` 为实验配置选择的卸载层数。

~~~bash
: "${CUDA_VISIBLE_DEVICES:?use the allocated CUDA devices}"
: "${WALKIE_EXPERIMENT_PORT:?choose a free loopback port}"
: "${WALKIE_GGUF:?set the approved local model path}"
: "${WALKIE_GPU_LAYERS:?set the planned GPU layer count}"
test -r "$WALKIE_GGUF"
llama-server --host 127.0.0.1 --port "$WALKIE_EXPERIMENT_PORT" \
  -c 1024 -t 4 -ngl "$WALKIE_GPU_LAYERS" --alias walkie-optimizer \
  -m "$WALKIE_GGUF"
~~~

等待实验服务就绪，在同一节点、同一作业的独立 checkout 运行对照。原始重写
输出用于评测，按原有评分器校验。

~~~bash
mkdir -p benchmark/results
PYTHONPATH=. python3 benchmark/optimizer_eval.py rewrite \
  --url "http://127.0.0.1:$WALKIE_EXPERIMENT_PORT" \
  --output benchmark/results/rewrite-gpu.jsonl
PYTHONPATH=. python3 benchmark/optimizer_eval.py score \
  --input benchmark/results/rewrite-gpu.jsonl \
  --name rewrite-gpu --output benchmark/results/rewrite-gpu.json
~~~

记录 Git SHA、输入哈希、模型哈希、命令、Python 与依赖版本、调度记录、
节点、GPU、驱动、CUDA、日志和回执。Mac 读回脱敏结果再决定产品改动。
当前日常运行保留本地 CPU 路径，实验服务只监听 Linux 节点回环地址。
