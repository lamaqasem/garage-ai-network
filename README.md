# garage-ai-network

An AI-based car fault diagnosis service that classifies a vehicle audio recording as
**belt**, **brake**, or **sway**, using a real trained 3-model ensemble. The service
runs on Proxmox VE, is reachable from anywhere via a stable public link, integrates
with WordPress, and includes a separate ContainerLab network demo. This README
documents the project exactly as it actually ran — including every real bug
encountered and how each was fixed.

---

## Actual Architecture Used

**The live, working deployment described in this README runs on WSL2** (Windows
Subsystem for Linux) — the same chain used throughout the project:

```
Windows → WSL2 (Ubuntu 24.04) → Docker → the app (port 8000)
                                              ↓
                                   zrok (stable URL) → WordPress
                                              +
                              ContainerLab (separate network demo)
```

**Separately, Proxmox VE itself has also been successfully installed and is fully
working** (VirtualBox-hosted, on a different machine), satisfying the course's
literal infrastructure requirement:

```
Windows → VirtualBox → Proxmox VE → Ubuntu Server VM (created, Docker not yet deployed)
```

The Proxmox host and the Ubuntu Server VM inside it are both running correctly — the
remaining step is deploying this same application onto that VM (cloning the repo,
`docker compose up`, then pointing zrok at it), which follows the identical process
already proven to work on WSL2. See "Proxmox Setup" below for what was achieved
there specifically, including four additional real bugs encountered and fixed along
the way.

> **Why WSL2 was used originally:** An earlier attempt at Proxmox-inside-VirtualBox
> failed on a different machine because its CPU did not support Nested
> Virtualization, so WSL2 was adopted as an equivalent Linux host to keep the
> project moving. Proxmox has since been revisited successfully on new hardware —
> see Bug #6 below for what was actually blocking it (it wasn't a hardware
> limitation after all).

---

## Repository Structure

```
garage-ai-network/
├── server/                          ← The application itself
│   ├── app.py                       ← FastAPI: /predict + /health + web UI at /
│   ├── predict.py                   ← Loads the 3 models + feature extraction + ensemble
│   ├── static/index.html            ← Audio upload + result page
│   ├── requirements.txt             ← scikit-learn==1.8.0 (see Bug #1 below)
│   ├── Dockerfile
│   └── model_data/                  ← Trained model artifacts (.pkl / .keras)
│
├── client/                          ← Optional: local multi-client testing
│
├── containerlab/
│   ├── topology.yml                 ← ★ Network demo: router + 2 clients, separate from the app
│   ├── topology-app-demo.yml        ← Optional bonus
│   └── README.md                    ← Detailed run/test instructions
│
├── integration/
│   └── wordpress-integration.md     ← WordPress plugin + Custom HTML code and guide
│
├── docs/                            ← Final report and presentation (for submission)
│
├── docker-compose.yml               ← ★ Deploys the app directly (server only, port 8000)
├── docker-compose.local-test.yml    ← Local multi-client testing (server + 3 test clients)
├── docker-compose.coolify.yml       ← Optional: Coolify-based deployment (alternative path,
│                                        also tested and working — see "Alternative Deployment"
│                                        below)
└── README.md                        ← This file
```

---

## Complete Steps From Scratch (WSL2 — the live deployment)

### 1) Set up a Linux environment (WSL2)

```powershell
# PowerShell, as Administrator
wsl --install -d Ubuntu-24.04
```
After restarting, open Ubuntu and set a username/password.

### 2) Install Docker

```bash
sudo apt update && sudo apt upgrade -y
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
```
(then `wsl --shutdown` from PowerShell, and reopen Ubuntu)

### 3) Copy the project into WSL

```bash
cd ~
cp /mnt/c/Users/<you>/Downloads/garage-ai-network.zip .
unzip garage-ai-network.zip
cd garage-ai-network
```

### 4) Clone and run the project

```bash
git clone https://github.com/lamaqasem/garage-ai-network.git
cd garage-ai-network
docker compose up --build
```
Success looks like:
```
INFO:predict:All models loaded successfully.
INFO:app:Models ready. Server is up.
INFO:     Uvicorn running on http://0.0.0.0:8000
```
Confirm it locally: `curl http://localhost:8000/health`.

### 5) Stable public URL via zrok

```bash
curl -sSf https://get.openziti.io/install.bash | sudo bash -s zrok
zrok enable <token from your myzrok.io account>
zrok reserve public http://localhost:8000 --unique-name garageai
zrok share reserved garageai
# → https://garageai.share.zrok.io (stable, doesn't change)
```

### 6) WordPress integration

On the WordPress page: a plain link/button pointing at the stable zrok URL (see
`integration/wordpress-integration.md` for the full write-up, including why a plain
link was used instead of an inline embed).

### 7) Build the ContainerLab network

```bash
bash -c "$(curl -sL https://get.containerlab.dev)"
cd containerlab
sudo containerlab deploy -t topology.yml

# Required: assign IP addresses manually (ContainerLab doesn't do this automatically)
docker exec clab-garage-network-router  ip addr add 172.20.1.1/24  dev eth1
docker exec clab-garage-network-router  ip addr add 172.20.2.1/24  dev eth2
docker exec clab-garage-network-client1 ip addr add 172.20.1.10/24 dev eth1
docker exec clab-garage-network-client2 ip addr add 172.20.2.10/24 dev eth1

# Also required: add the routes manually (see Bug #4)
docker exec clab-garage-network-client1 ip route add 172.20.2.0/24 via 172.20.1.1
docker exec clab-garage-network-client2 ip route add 172.20.1.0/24 via 172.20.2.1

docker exec -it clab-garage-network-client1 ping -c 3 172.20.2.10
```

---

## Proxmox Setup (Achieved Separately — App Deployment Pending)

To satisfy the course's literal infrastructure requirement, Proxmox VE was also set
up from scratch on a separate machine, independent of the WSL2 deployment above.
**Proxmox itself and an Ubuntu Server VM inside it are both up and running** — the
next step (not yet done) is deploying this same application onto that VM, which is
simply steps 3–7 above repeated inside that VM instead of WSL2.

### What was done

1. **Installed Proxmox VE inside VirtualBox.** Nested Virtualization initially
   appeared blocked, but the actual cause turned out to be Windows' own
   Virtualization-Based Security (VBS) reserving the CPU's virtualization
   extensions — not a hardware limitation. See Bug #6.
   ```powershell
   cd "C:\Program Files\Oracle\VirtualBox"
   .\VBoxManage modifyvm "Proxmox-VE" --nested-hw-virt on
   ```
2. **Created an Ubuntu Server VM inside Proxmox** via the web UI
   (`https://<proxmox-ip>:8006` → Create VM), sized to fit within Proxmox's own
   resource allocation (2 vCPUs, 2048 MB RAM) — see Bugs #7 and #8 for why larger
   sizes failed.
3. **Diagnosed and fixed a network-reachability issue** after switching Wi-Fi
   networks — Proxmox's management interface was configured with a static IP from
   the installer rather than DHCP. See Bug #9.

### Remaining to reach full parity with the WSL2 deployment

- [ ] Install Docker inside the Ubuntu Server VM
- [ ] Clone the repo and run `docker compose up --build` there
- [ ] Point a zrok reserved share at that VM's app instance
- [ ] (Optional) Deploy the ContainerLab topology on the same VM

---

## Alternative Deployment: Coolify

A Git-based deployment platform (Coolify) was also installed and fully tested as an
alternative to running `docker compose up` directly — useful if a managed
dashboard/redeploy workflow is preferred. It deploys `docker-compose.coolify.yml`.
This path is fully documented in the project report, including the two Coolify-
specific bugs encountered (#2 and #3 below). It is not required for the primary
deployment described above.

---

## The Real Bugs Encountered and Fixed

| # | Bug | Cause | Fix |
|---|---|---|---|
| 1 | `LogisticRegression object has no attribute 'multi_class'` | Models were trained with scikit-learn 1.8.0, server pinned 1.5.0 | Pinned the correct version + `docker compose build --no-cache` |
| 2 | *(Coolify path)* Coolify showed 4 domain fields (server + 3 clients) | Coolify read the local `docker-compose.yml` instead of the deployment file | Corrected the path, then permanently consolidated to unambiguous filenames |
| 3 | *(Coolify path)* `Bind for 0.0.0.0:8080 failed: port is already allocated` | Port 8080 is permanently held by Coolify's internal Traefik proxy | Remapped the app to port 8081 |
| 4 | `ping` failed with 100% loss on the ContainerLab network | Route-adding commands ran before IP addresses were assigned | Added the routes manually after addressing |
| 5 | WordPress.com strips `<script>`/`<iframe>` on publish | Automatic security sanitization on WordPress.com's free plan | Stable link (zrok) + plain button instead of inline embed |
| 6 | Ubuntu VM hung at boot inside Proxmox (Nested Virtualization) | Windows' VBS/Hyper-V silently reserved the CPU's virtualization extensions, even without Hyper-V manually enabled | Disabled Memory Integrity (Core Isolation) in Windows Security |
| 7 | `TASK ERROR: MAX 2 vcpus allowed per VM on this node` | Requested more vCPUs for the Ubuntu VM than Proxmox itself had available (Proxmox's own VirtualBox VM was only given 2) | Reduced the Ubuntu VM to 2 vCPUs |
| 8 | `kvm: cannot set up guest memory... Cannot allocate memory` | Same cause as #7, but for RAM | Reduced the Ubuntu VM's memory to fit within Proxmox's own allocation |
| 9 | Proxmox's web UI became unreachable after switching Wi-Fi networks | Proxmox's network was configured with a **static** IP (from the installer) rather than DHCP, so it kept trying to use an address that didn't exist on the new network | Edited `/etc/network/interfaces` to use `dhcp` instead of a static address, then `systemctl restart networking` |

Full details for each bug (root cause, exact commands) are documented in the report
(`docs/Garage_AI_Network_Report.docx`).

---

## Technical Note on the Model

The ensemble used: Traditional ML (weight 0.0) + CNN (weight 0.8) + Transfer
Learning/YAMNet (weight 0.2) → **Macro-F1 = 0.8723** on 133 test samples (87.2%
accuracy). Feature extraction parameters (n_mfcc=40, n_mels=128, hop_length=512,
target_sr=22050, target_duration=5s) were taken from the original `config.pkl` and
`features.csv`.

---

## Project Status

- ✅ Application running live on WSL2 (Docker, verified working)
- ✅ Reachable from any network via a stable zrok link
- ✅ WordPress integration working via that link
- ✅ Network (ContainerLab) running and verified (0% packet loss)
- ✅ Application also verified working via the alternative Coolify path
- ✅ Proxmox VE installed and running (VirtualBox-hosted), Ubuntu Server VM created inside it
- ⏳ Deploying the application onto that Proxmox-hosted VM (next step — process identical to the WSL2 steps above)
- ✅ Final report and presentation in `docs/`
