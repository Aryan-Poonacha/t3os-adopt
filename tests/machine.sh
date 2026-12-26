#!/usr/bin/env bash
# The whole life of an install on a throwaway Ubuntu machine: the first release of this tool, an update to
# this one, every choice on and off again, an edit of the owner, undo.
# It changes the machine, so it runs only in CI.
set -Eeuo pipefail
trap 'echo "::error file=tests/machine.sh,line=$LINENO::$BASH_COMMAND" >&2' ERR
[[ ${CI:-} == true ]] || { echo "this is for a throwaway machine" >&2; exit 1; }
cd "$(dirname "$0")/.."
sudo loginctl enable-linger "$USER"
export XDG_RUNTIME_DIR=/run/user/$(id -u)
until systemctl --user show-environment >/dev/null 2>&1; do sleep 1; done

# What the owner has: agents with their own settings, a service, a file with a date.
npm install -g --silent @anthropic-ai/claude-code
mkdir -p ~/.claude ~/.codex ~/.config/systemd/user
printf 'model = "mine"\n\n[mcp_servers.mine]\ncommand = "true"\n' >~/.codex/config.toml
claude mcp add --scope user mine -- true >/dev/null
printf '[Service]\nExecStart=/usr/bin/python3 -m http.server 8123\n[Install]\nWantedBy=default.target\n' >~/.config/systemd/user/mine.service
systemctl --user enable --now mine.service
sudo sysctl -q kernel.panic=7
inventory() { sudo find /etc /usr/local/{bin,sbin,lib,share} -xdev \( -type f -o -type l \) | LC_ALL=C sort; }

export DEBIAN_FRONTEND=noninteractive
# The image has more accounts. t3os is for one user, so plan must stop, and pass without them.
sudo useradd -m -s /bin/bash guest
if ./t3os-adopt plan >/tmp/plan; then echo "plan accepts a second user" >&2; exit 1; fi
grep -q guest /tmp/plan
for name in $(getent passwd | awk -F: -v me="$(id -u)" '$3 >= 1000 && $3 < 60000 && $3 != me { print $1 }'); do
  sudo usermod -s /usr/sbin/nologin "$name"
done
./t3os-adopt plan
inventory >/tmp/before
suspend() { systemctl is-enabled suspend.target || true; }  # it fails when the answer is "masked"
step() { echo "::group::$*"; "$@"; echo "::endgroup::"; }
git show ad8ca82:t3os-adopt >/tmp/first && chmod +x /tmp/first
step /tmp/first apply
if ./t3os-adopt check >/dev/null 2>&1; then echo "check accepts an old version" >&2; exit 1; fi
step ./t3os-adopt apply
[[ $(wc -l </var/lib/t3os/history.jsonl) == 2 ]]
t3os info | tee /dev/stderr | grep -q '0.0.6'
t3os update | grep -q 't3os-adopt apply' || [[ $(t3os update) == *"0.0.6"* ]]
grep -q 'def listens' /usr/local/bin/t3os-space
export PATH=$HOME/.local/bin:$PATH
for tool in delta lazygit tig just tokei cloc yt-dlp go; do command -v "$tool" >/dev/null; done

# Every choice that works here (there is no tailnet), and back. A choice stays for later runs.
step ./t3os-adopt apply --with all --without tailnet
[[ $(suspend) == masked ]]
sudo nft list table inet t3os | grep reject >/dev/null
[[ $(sysctl -n kernel.panic_on_oops) == 1 ]]
sudo visudo -cf /etc/sudoers.d/90-t3os >/dev/null
step ./t3os-adopt apply | tee /tmp/repeat
if grep '^Packages:' /tmp/repeat; then echo "a repeat installs packages again" >&2; exit 1; fi
[[ $(suspend) == masked ]]
step ./t3os-adopt apply --without always-on --without firewall --without watchdog --without sudo
[[ $(suspend) != masked ]]
if sudo nft list table inet t3os 2>/dev/null; then echo "the firewall stays" >&2; exit 1; fi
[[ ! -e /etc/sudoers.d/90-t3os && $(wc -l </var/lib/t3os/history.jsonl) == 2 ]]
t3os info
curl -fsS localhost:8123 >/dev/null
grep -q 'model = "mine"' ~/.codex/config.toml
[[ $(grep -c '^\[mcp_servers.desktop\]' ~/.codex/config.toml) == 1 ]]
claude mcp get mine >/dev/null

# An edit of the owner stops apply, and stays after undo.
echo "- mine" | sudo tee -a /etc/t3os/AGENTS.md >/dev/null
if ./t3os-adopt apply >/tmp/again 2>&1; then echo "apply overwrites an edit" >&2; exit 1; fi
grep -q 'AGENTS.md was edited' /tmp/again

./t3os-adopt undo
grep -q -- '- mine' /etc/t3os/AGENTS.md
sudo rm -r /etc/t3os
[[ $(sysctl -n kernel.panic) == 7 ]]
inventory >/tmp/after
if left=$(LC_ALL=C comm -13 /tmp/before /tmp/after | grep -iE 't3os|claude|codex|\.target$|tmp\.mount|watchdog|performance'); then echo "::error::left behind: ${left//$'\n'/ }"; exit 1; fi
diff <(printf 'model = "mine"\n\n[mcp_servers.mine]\ncommand = "true"\n') ~/.codex/config.toml
if claude mcp get desktop >/dev/null 2>&1; then echo "the desktop server stays" >&2; exit 1; fi
claude mcp get mine >/dev/null
if grep 't3os-adopt$' ~/.bashrc; then echo "the line in .bashrc stays" >&2; exit 1; fi
curl -fsS localhost:8123 >/dev/null
echo "OK: installed, updated, changed, checked, and undone"
