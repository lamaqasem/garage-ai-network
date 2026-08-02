# Garage AI Network — Complete Project Summary
### Everything we did, every command we ran, why, and what each file does.

---

## 1. What the project actually is

**Garage AI Network** is a client–server AI service that diagnoses car faults from an
audio recording. A user uploads a sound clip; the server runs a real trained
machine-learning ensemble and returns one of three diagnoses: **belt**, **brake**, or
**sway** — along with a confidence score and a breakdown of what each of the three
component models predicted individually.

The ensemble combines:
- **Traditional ML** — a Random Forest trained on 84 hand-engineered audio features
  (MFCCs, zero-crossing rate, spectral centroid/bandwidth, RMS energy).
- **CNN** — a convolutional network trained on Mel-spectrogram images of the audio.
- **Transfer Learning** — Google's pretrained **YAMNet** model extracts audio
  embeddings; a Logistic Regression classifier sits on top of them.

The three predictions are combined with weights **(0.0, 0.8, 0.2)**. Measured
performance on the held-out test set: **macro-F1 = 0.8723** (87.2% accuracy, 133 test
samples).

---

## 2. What the doctor asked for vs. what we actually used

This is the most important table for the discussion — know it cold.

| # | Doctor's original requirement | What we used / did instead | Status |
|---|---|---|---|
| 1 | Proxmox VE (old PC or VM on laptop) | **WSL2** (Windows Subsystem for Linux) — the laptop's CPU doesn't support Nested Virtualization, which Proxmox needs when hosted inside VirtualBox. WSL2 runs real Ubuntu directly, with no hypervisor layer needed. | Substituted (justified hardware limitation) |
| 2 | Ubuntu Server on top of Proxmox | Ubuntu 24.04 running natively inside WSL2 | Substituted (same OS, different host layer) |
| 3 | Pick a project idea from the course portal, deploy it via the platform mentioned ("Coolify") | **Coolify** was installed and used literally as asked — the AI diagnosis app was deployed through it from a GitHub repository | ✅ Done as requested |
| 4 | ContainerLab: router + clients, test connectivity | Built exactly this: 1 router + 2 clients on separate subnets, connectivity verified with ping + traceroute | ✅ Done as requested |
| 5 | Integration with WordPress or another system | Did **not** install real WordPress. Instead, built and successfully tested a standalone cross-origin HTML page (different port, simulating an external site) that calls the API directly — proves the integration mechanism (CORS) works | Substituted / proof-of-concept |
| 6 | Final demo: see the network → connect it to the app → try the app | Matches exactly: network demo, app link, live working app | ✅ Done as requested |

---

## 3. Complete command-by-command log, in order

### Phase 1 — WSL2 setup (replacing Proxmox)
```powershell
# PowerShell, run as Administrator
wsl --install -d Ubuntu-24.04
# → asked for a restart, then re-ran the same command to finish provisioning
wsl --install -d Ubuntu-24.04
```
**Why:** installs a real Ubuntu 24.04 environment directly on Windows, no VM/hypervisor
needed. First launch asked for a UNIX username/password (separate from the Windows
login).

### Phase 2 — Docker installation
```bash
sudo apt update && sudo apt upgrade -y
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
```
```powershell
wsl --shutdown        # from PowerShell, to apply the new group membership
```
```bash
docker ps              # verify — should run without "permission denied"
```
**Why:** Docker is required to build and run the containerized application. The
`usermod` step lets Docker run without typing `sudo` every time.

### Phase 3 — Copying the project into WSL
```bash
cd ~
cp /mnt/c/Users/Yoga/Downloads/garage-ai-network.zip .
sudo apt install unzip -y
unzip garage-ai-network.zip
cd garage-ai-network
```
**Why:** Windows drives are visible inside WSL under `/mnt/c/...`, so the project zip
just gets copied across and unzipped like any Linux file.

### Phase 4 — Running the app locally (first test)
```bash
docker compose up --build
```
**Why:** builds the Docker image (installs ffmpeg, Python deps, copies the code and
trained model files) and starts the FastAPI server. Success is confirmed by:
```
INFO:predict:All models loaded successfully.
INFO:app:Models ready. Server is up.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### Phase 5 — 🐛 Real Bug #1: scikit-learn version mismatch
First `/predict` call returned:
```
'LogisticRegression' object has no attribute 'multi_class'
```
Root cause (found in the startup logs): models were trained with scikit-learn 1.8.0,
but `requirements.txt` pinned 1.5.0.
```bash
sed -i 's/scikit-learn==1.5.0/scikit-learn==1.8.0/' server/requirements.txt
docker compose build --no-cache server
docker compose up
```
**Why `--no-cache`:** forces Docker to actually reinstall the corrected dependency
instead of reusing the old cached layer.

### Phase 6 — Pushing the project to GitHub
```bash
git init
git add .
git commit -m "Initial deploy"
```
Failed first with "Author identity unknown" →
```bash
git config --global user.email "you@example.com"
git config --global user.name "Your Name"
git commit -m "Initial deploy"
```
```bash
git remote add origin https://github.com/lamaqasem/garage-ai-network.git
git push -u origin main
```
Failed first with "Password authentication is not supported" (GitHub no longer
accepts real passwords) → generated a **Personal Access Token** at
github.com/settings/tokens (scope: `repo`), then:
```bash
git push -u origin main
# Username: lamaqasem
# Password: <pasted the ghp_... token instead of a real password>
```
Optional convenience so the token isn't needed every time:
```bash
git config --global credential.helper store
```

### Phase 7 — Installing Coolify
```bash
curl -fsSL https://cdn.coollabs.io/coolify/install.sh | sudo bash
```
**Why:** Coolify is a self-hosted, Git-based deployment platform — it only needs
Docker, not Proxmox specifically. Afterwards, `http://localhost:8000` was opened and
an admin account was registered (first user = admin automatically).

### Phase 8 — Configuring the application in Coolify
Done through the web UI (no commands):
1. Onboarding wizard → **"This Machine"** as the server (same host running Coolify).
2. **+New → Public Repository** → `https://github.com/lamaqasem/garage-ai-network`
3. Build Pack: **Docker Compose**, Branch: `main`
4. Docker Compose Location: `/docker-compose.coolify.yml`

### Phase 9 — 🐛 Real Bug #2: Coolify parsed the wrong compose file
The configuration screen showed **4** domain fields (server, client1, client2,
client3) instead of just one (server). Coolify had read the local-testing
`docker-compose.yml` instead of `docker-compose.coolify.yml`.
**Fix:** re-entered the correct path in **Docker Compose Location**, clicked **Save**,
then **Reload Compose File** — the Domains section then correctly showed only
"Domains for server".

### Phase 10 — First deploy attempt → 🐛 Real Bug #3: port conflict
Clicked **Deploy**. Failed with:
```
Error response from daemon: failed to set up container networking:
Bind for 0.0.0.0:8080 failed: port is already allocated
```
Diagnosed with:
```bash
docker ps -a
```
This revealed `coolify-proxy` (Traefik, Coolify's own internal reverse proxy)
**permanently** binds port 8080 — it's not a leftover container, so it can't be
freed.
**Fix:** changed the app's own port mapping to a free port:
```bash
nano docker-compose.coolify.yml
# changed:  ports: - "8080:8000"
# to:       ports: - "8081:8000"
git add docker-compose.coolify.yml
git commit -m "Use port 8081 to avoid conflict with Coolify's own Traefik proxy"
git push
```
Then clicked **Redeploy** in Coolify. Result: **Deployment is Finished**, status
**Running**, and the app became reachable at `http://localhost:8081` — confirmed
working, with the same "All models loaded successfully" logs as the local test.

### Phase 11 — ContainerLab network simulation
```bash
bash -c "$(curl -sL https://get.containerlab.dev)"
cd ~/garage-ai-network/containerlab
sudo containerlab deploy -t topology.yml
```
First connectivity test failed completely:
```bash
docker exec -it clab-garage-network-client1 ping -c 3 172.20.2.10
# 100% packet loss
```
Investigation:
```bash
docker exec clab-garage-network-client1 ip addr   # only "lo" and "eth0" existed — no eth1 link!
```
**Fix attempt 1** — redeploy from scratch:
```bash
sudo containerlab destroy -t topology.yml
sudo containerlab deploy -t topology.yml
```
This time `eth1` existed. Manually assigned the topology's IP addresses (a deliberate
manual step, documented in `topology.yml`):
```bash
docker exec clab-garage-network-router  ip addr add 172.20.1.1/24  dev eth1
docker exec clab-garage-network-router  ip addr add 172.20.2.1/24  dev eth2
docker exec clab-garage-network-client1 ip addr add 172.20.1.10/24 dev eth1
docker exec clab-garage-network-client2 ip addr add 172.20.2.10/24 dev eth1
```
Ping still failed (100% loss). Reviewing the deploy log revealed:

### 🐛 Real Bug #4: routing commands executed before addressing
```
ERRO Failed to execute command command="ip route add 172.20.2.0/24 via 172.20.1.1"
     node=client1  stderr: Error: Nexthop has invalid gateway.
```
**Root cause:** ContainerLab runs its configured startup commands (installing
packages, adding routes) *immediately* after creating the containers — which was
*before* the manual IP-address-assignment step above had run. The gateway address
referenced by the route command didn't exist yet, so the route silently failed.
**Fix** — add the missing routes manually, now that addressing was in place:
```bash
docker exec clab-garage-network-client1 ip route add 172.20.2.0/24 via 172.20.1.1
docker exec clab-garage-network-client2 ip route add 172.20.1.0/24 via 172.20.2.1
```
**Verification:**
```bash
docker exec -it clab-garage-network-client1 ping -c 3 172.20.2.10
# 3 packets transmitted, 3 received, 0% packet loss ✅

docker exec -it clab-garage-network-client1 traceroute 172.20.2.10
# 1  172.20.1.1 (router)
# 2  172.20.2.10 (client2)   ← confirms traffic passes through the router
```

### Phase 12 — WordPress / CORS integration proof
```bash
mkdir ~/wordpress-integration-test
cd ~/wordpress-integration-test
cp /mnt/c/Users/Yoga/Downloads/test-integration.html .
python3 -m http.server 5500
```
Opened `http://localhost:5500/test-integration.html` in the browser — a page served
from a completely different port (simulating an independent website such as
WordPress), with no code relationship to the project. It called
`http://localhost:8000/predict` directly via `fetch()` and successfully returned a
diagnosis, with no CORS errors. This proves any external site can integrate with the
API without any change to the server.

---

## 4. Every file in the project, and what it does

```
garage-ai-network/
├── server/
│   ├── app.py                → FastAPI server. Routes: GET / (web UI), GET /health,
│   │                            POST /predict. CORS enabled so external sites can
│   │                            call it directly.
│   ├── predict.py             → All the AI logic: loads the 3 trained models once at
│   │                            startup, extracts audio features (MFCC, Mel-spectrogram,
│   │                            YAMNet embeddings), runs each model, combines them by
│   │                            the ensemble weights, returns the final diagnosis.
│   ├── static/index.html      → The browser upload page shown at http://server:8000/
│   ├── requirements.txt       → Python dependencies (fastapi, tensorflow, librosa,
│   │                            scikit-learn==1.8.0 — the version that fixed Bug #1).
│   ├── Dockerfile             → Builds the server image: installs ffmpeg/libsndfile1,
│   │                            installs Python deps, copies app code + model_data.
│   └── model_data/            → The actual trained model files:
│         best_traditional_model.pkl, cnn_model.keras, best_transfer_model.pkl,
│         scaler.pkl, label_encoder.pkl, config.pkl, mel_stats.pkl,
│         ensemble_config.pkl
│
├── client/
│   ├── client.py               → A simple script that sends an audio file to the
│   │                              server — used for local multi-client testing only,
│   │                              not part of the deployed app.
│   ├── requirements.txt, Dockerfile, sample_sounds/
│
├── containerlab/
│   ├── topology.yml            → ★ The network demo requested by the doctor: router +
│   │                              client1 + client2 on separate subnets. Completely
│   │                              separate from the AI app.
│   ├── topology-app-demo.yml   → Optional bonus: runs the actual AI app inside
│   │                              ContainerLab instead of Coolify. Not required.
│   └── README.md                → How to deploy/test/destroy the network topology.
│
├── integration/
│   └── wordpress-integration.md → Full write-up + working code (Custom HTML block AND
│                                   a complete WordPress plugin shortcode) for embedding
│                                   the diagnosis tool in a WordPress site.
│
├── docker-compose.yml           → Local testing only: server + 3 client containers
│                                   together, for trying multi-client behavior.
├── docker-compose.coolify.yml   → ★ The file Coolify actually deploys: just the
│                                   server service, port mapped to 8081 (after
│                                   Bug #3's fix) instead of 8080.
└── README.md                     → Full project documentation and step-by-step guide.
```

**Extra file created outside the main project** (for the integration proof):
`test-integration.html` — a polished, standalone demo page with a waveform animation,
drag-and-drop upload, and a live confidence gauge, built specifically to prove the
cross-origin integration works, served from a different port than the app itself.

---

## 5. Deliverables produced for submission

| File | What it is |
|---|---|
| `garage-ai-network.zip` | The full project source code |
| `Garage_AI_Network_Report.docx` | Full written report (18 pages) — architecture, AI model, every bug encountered with real screenshots, results |
| `Garage_AI_Network_Deployment.pptx` | Presentation deck (16 slides) — same journey, visual, with real screenshots of every step and every bug |
| `test-integration.html` | The standalone cross-origin integration demo page |

---

## 6. One-paragraph version (if you just need the gist fast)

We built an AI ensemble (Random Forest + CNN + YAMNet transfer learning) that
diagnoses car faults from audio at 87.23% macro-F1, wrapped it in a FastAPI server,
and containerized it with Docker. Because the laptop couldn't run Proxmox (no Nested
Virtualization support), we used WSL2 as an equivalent Linux host instead. We
deployed the app locally with Docker Compose, then published it through Coolify from
a GitHub repository — hitting and fixing three real bugs along the way (a
scikit-learn version mismatch, Coolify reading the wrong compose file, and a port
conflict with Coolify's own proxy). Separately, we built and debugged a ContainerLab
network (router + 2 clients), fixing a routing-order issue before achieving verified
0%-packet-loss connectivity. Finally, we proved WordPress/third-party integration is
possible by successfully calling the API from a completely separate origin, thanks to
CORS being enabled on the server.
