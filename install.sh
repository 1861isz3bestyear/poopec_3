#!/bin/sh
set -eu
project=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
uv_bin=$(command -v uv || echo "$HOME/.local/bin/uv")
app=/opt/poopec_3
config=/etc/poopec_3
legacy_state=${XDG_STATE_HOME:-"$HOME/.local/state"}/poopec_3
legacy_env="$HOME/.config/poopec_3/live.env"

# Keep the interpreter and installed package outside the operator's home.
sudo install -d -m 0755 "$app" "$app/releases" "$app/python"
release=$(sudo mktemp -d "$app/releases/release.XXXXXXXX")
sudo chmod 0755 "$release"
sudo install -m 0644 "$project/pyproject.toml" "$project/uv.lock" "$project/.python-version" "$release/"
sudo install -d -m 0755 "$release/poopec_3"
sudo install -m 0644 "$project"/poopec_3/*.py "$release/poopec_3/"
sudo install -d -m 0755 "$release/poopec_3/gex_calculator"
sudo install -m 0644 "$project"/poopec_3/gex_calculator/*.py "$release/poopec_3/gex_calculator/"
sudo env UV_PYTHON_INSTALL_DIR="$app/python" UV_LINK_MODE=copy "$uv_bin" sync \
    --project "$release" --locked --managed-python --no-editable
sudo install -d -m 0700 "$config"
if ! sudo test -e "$config/live.env"; then
    source_env="$project/live.env.example"
    if [ -f "$legacy_env" ]; then source_env=$legacy_env; fi
    sudo install -m 0600 "$source_env" "$config/live.env"
fi

# Retire the earlier user unit before copying its SQLite state.
if [ -f "$HOME/.config/systemd/user/poopec_3.service" ]; then
    systemctl --user disable --now poopec_3.service
fi
if [ -d "$legacy_state" ] && ! sudo test -e "$config/.state-imported"; then
    private=/var/lib/private/poopec_3
    if sudo test -e "$private" || sudo test -e /var/lib/poopec_3; then
        echo 'Both old and system service state exist. Reconcile them before installation.' >&2
        exit 1
    fi
    sudo install -d -m 0700 /var/lib/private
    stage=$(sudo mktemp -d /var/lib/private/poopec_3-import.XXXXXXXX)
    sudo cp -a "$legacy_state/." "$stage/"
    sudo mv -T "$stage" "$private"
    sudo touch "$config/.state-imported"
fi
sudo ln -s "$release" "$release.current"
sudo mv -Tf "$release.current" "$app/current"
sudo install -m 0644 "$project/poopec_3.service" /etc/systemd/system/poopec_3.service
sudo systemctl daemon-reload
