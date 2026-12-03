#!/usr/bin/env bash
# Prepara a VM do Bula Clara (docs/docker.md, "VM"). Pode rodar de novo sem estragar nada.
# Uso, na VM, a partir de uma pasta com este script e o deploy.sh:
#   sudo bash preparar-vm.sh "<chave pública do deploy>" "<origem do app na Vercel>"
set -euo pipefail
CHAVE_DEPLOY="${1:?falta a chave pública do deploy}"
ORIGEM_DO_APP="${2:?falta a origem do app, ex.: https://bula-clara.vercel.app}"
DIR=/opt/bula-clara
AQUI="$(cd "$(dirname "$0")" && pwd)"
export DEBIAN_FRONTEND=noninteractive

echo "== pacotes e atualizações de segurança automáticas"
apt-get update
apt-get -y -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold upgrade
apt-get install -y ca-certificates curl git ufw fail2ban unattended-upgrades
echo 'APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";' > /etc/apt/apt.conf.d/20auto-upgrades

echo "== Docker (repositório oficial)"
if ! command -v docker >/dev/null; then
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
  # shellcheck disable=SC1091  # o /etc/os-release só existe na VM
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
    > /etc/apt/sources.list.d/docker.list
  apt-get update
  apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi
cat > /etc/docker/daemon.json <<'EOF'
{ "log-driver": "json-file", "log-opts": { "max-size": "10m", "max-file": "3" } }
EOF
systemctl restart docker

echo "== swap de 2 GB"
if ! swapon --show | grep -q /swapfile; then
  fallocate -l 2G /swapfile
  chmod 600 /swapfile
  mkswap /swapfile
  swapon /swapfile
fi
grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
echo 'vm.swappiness=10' > /etc/sysctl.d/90-bula-clara.conf
sysctl --system >/dev/null

echo "== firewall (o Docker publica 80/443 por conta própria; o ufw fecha o resto)"
ufw default deny incoming
ufw default allow outgoing
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
ufw allow 443/udp
ufw --force enable

echo "== SSH só por chave e fail2ban"
# 00-: o sshd fica com o primeiro valor que lê, e o 50-cloud-init.conf da Azure vem depois.
rm -f /etc/ssh/sshd_config.d/90-bula-clara.conf
cat > /etc/ssh/sshd_config.d/00-bula-clara.conf <<'EOF'
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
EOF
systemctl reload ssh
systemctl enable --now fail2ban

echo "== usuário deploy, preso ao deploy.sh"
id deploy >/dev/null 2>&1 || useradd --create-home --shell /bin/bash deploy
usermod -aG docker deploy
# O script fica fora da pasta do deploy e é do root: o usuário deploy não consegue trocá-lo.
install -o root -g root -m 0755 "$AQUI/deploy.sh" /usr/local/bin/bula-clara-deploy
install -d -o root -g root -m 0755 /home/deploy/.ssh
echo "command=\"/usr/local/bin/bula-clara-deploy\",no-pty,no-port-forwarding,no-agent-forwarding,no-X11-forwarding $CHAVE_DEPLOY" \
  > /home/deploy/.ssh/authorized_keys
chown root:root /home/deploy/.ssh/authorized_keys
chmod 0644 /home/deploy/.ssh/authorized_keys

echo "== pasta da produção"
install -d -o deploy -g deploy -m 0750 "$DIR"
echo "ORIGEM_DO_APP=$ORIGEM_DO_APP" > "$DIR/config.env"
chown deploy:deploy "$DIR/config.env"

echo "Pronto. Próximo: o primeiro deploy (sudo -u deploy /usr/local/bin/bula-clara-deploy)."
