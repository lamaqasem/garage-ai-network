# garage-ai-network

An AI-based car fault diagnosis service that classifies a vehicle audio recording as
**belt**, **brake**, or **sway**, using a real trained 3-model ensemble. The service
is deployed as a web app, plus a separate ContainerLab network demo, and a WordPress
integration. This README documents the project exactly as it actually ran — including
every real bug encountered and how each was fixed.

---

## Actual Architecture Used

```
Windows → WSL2 (Ubuntu 24.04) → Docker → Coolify → ContainerLab
                                              ↓
                                   zrok (stable URL) → WordPress
```

> **Note:** The original plan was `Proxmox VE` instead of WSL2. The development
> machine's CPU does not support **Nested Virtualization** (a hardware feature),
> which caused a recurring "Booting from Hard Disk" failure when trying to run
> Ubuntu Server as a VM inside Proxmox inside VirtualBox. Rather than lose more
> time, **WSL2** was used instead — a genuine Linux environment running directly
> alongside Windows, with no hypervisor layer. The technical result is identical to
> what Proxmox would have provided; only the hosting layer (where Linux physically
> runs) differs, not any part of the application or network itself.

---

## Repository Structure

```
garage-ai-network/
├── server/                          ← The actual application (deployed via Coolify)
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
├── docker-compose.yml               ← ★ The canonical file Coolify deploys (server only, port 8081)
├── docker-compose.local-test.yml    ← Local testing only (server + 3 test clients)
└── README.md                        ← This file
```

---

## Complete Steps From Scratch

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

### 3) Copy the project and run it locally

```bash
cd ~
cp /mnt/c/Users/<you>/Downloads/garage-ai-network.zip .
unzip garage-ai-network.zip
cd garage-ai-network
docker compose -f docker-compose.local-test.yml up --build
```
Success looks like:
```
INFO:predict:All models loaded successfully.
INFO:app:Models ready. Server is up.
INFO:     Uvicorn running on http://0.0.0.0:8000
```
Test it at `http://localhost:8000` or `http://localhost:8000/docs`.

### 4) Push the project to GitHub

```bash
git init
git add .
git commit -m "Initial deploy"
git remote add origin https://github.com/<username>/garage-ai-network.git
git push -u origin main
```
(GitHub requires a Personal Access Token instead of a password — create one at
github.com/settings/tokens)

### 5) Install Coolify and deploy the app

```bash
curl -fsSL https://cdn.coollabs.io/coolify/install.sh | sudo bash
```
Open `http://localhost:8000`, register an account, and choose **This Machine** as the
server. Then: **+New → Public Repository** → repo URL → Build Pack: **Docker
Compose** → Docker Compose Location: **leave empty** (Coolify finds
`docker-compose.yml` automatically) → **Deploy**.

### 6) Build the ContainerLab network

```bash
bash -c "$(curl -sL https://get.containerlab.dev)"
cd containerlab
sudo containerlab deploy -t topology.yml

# Required: assign IP addresses manually (ContainerLab doesn't do this automatically)
docker exec clab-garage-network-router  ip addr add 172.20.1.1/24  dev eth1
docker exec clab-garage-network-router  ip addr add 172.20.2.1/24  dev eth2
docker exec clab-garage-network-client1 ip addr add 172.20.1.10/24 dev eth1
docker exec clab-garage-network-client2 ip addr add 172.20.2.10/24 dev eth1

# Also required: add the routes manually (see Bug #4 below)
docker exec clab-garage-network-client1 ip route add 172.20.2.0/24 via 172.20.1.1
docker exec clab-garage-network-client2 ip route add 172.20.1.0/24 via 172.20.2.1

docker exec -it clab-garage-network-client1 ping -c 3 172.20.2.10
```

### 7) Stable public URL + WordPress integration

```bash
curl -sSf https://get.openziti.io/install.bash | sudo bash -s zrok
zrok enable <token from your myzrok.io account>
zrok reserve public http://localhost:8081 --unique-name garageai
zrok share reserved garageai
# → https://garageai.share.zrok.io (stable, doesn't change)
```
On the WordPress page: a plain link/button pointing to this URL (see
`integration/wordpress-integration.md`).

---

## The Five Real Bugs Encountered and Fixed

| # | Bug | Cause | Fix |
|---|---|---|---|
| 1 | `LogisticRegression object has no attribute 'multi_class'` | Models were trained with scikit-learn 1.8.0, server pinned 1.5.0 | Pinned the correct version + `docker compose build --no-cache` |
| 2 | Coolify showed 4 domain fields (server + 3 clients) | Coolify read the local `docker-compose.yml` instead of the deployment file | Corrected the path, then permanently consolidated to unambiguous filenames |
| 3 | `Bind for 0.0.0.0:8080 failed: port is already allocated` | Port 8080 is permanently held by Coolify's internal Traefik proxy | Remapped the app to port 8081 |
| 4 | `ping` failed with 100% loss on the ContainerLab network | Route-adding commands ran before IP addresses were assigned | Added the routes manually after addressing |
| 5 | WordPress.com strips `<script>`/`<iframe>` on publish | Automatic security sanitization on WordPress.com's free plan | Stable link (zrok) + plain button instead of inline embed |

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

- ✅ Application running locally and via Coolify
- ✅ Network (ContainerLab) running and verified (0% packet loss)
- ✅ WordPress integration working via a stable zrok link
- ✅ Final report and presentation in `docs/`
