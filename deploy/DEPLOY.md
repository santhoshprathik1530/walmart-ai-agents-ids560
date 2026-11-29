# Deploy the Forecasting Exception Investigation on the Oracle Cloud free VM

The app is the Streamlit dashboard (`app/dashboard.py`) on the ML model's v4 package: 127 flagged store-weeks, with the
agent's saved answers for the Top 20. It runs in one Docker container on port 80, restarts by itself after a reboot, and
works on both free VM shapes (Ampere A1 ARM, or AMD micro with 1 GB RAM; the script adds swap on small VMs).

The app is fully open: anyone with the link can browse, click **Run the agent** and use the chat. Live runs and chat use
the OpenRouter key on the VM. They try Claude Haiku 5.5 first and fall back to OpenRouter's free models when Haiku is not
available (for example when the credit is used up), so set a credit limit on the key at openrouter.ai/settings/keys.

## 1. One time, in the Oracle console: open port 80

Networking → Virtual cloud networks → your VCN → Security Lists → Default Security List → **Add Ingress Rules**:
Source CIDR `0.0.0.0/0`, IP protocol TCP, destination port `80`. (The VM's own firewall is opened by the script.)

## 2. On the Mac: build the bundle and copy it to the VM

```bash
bash deploy/make_bundle.sh
```

```bash
scp -i <your-private-key> deploy/dist/walmart_store_app.tar.gz <user>@<vm-public-ip>:~/
```

`<user>` is `ubuntu` on Ubuntu images and `opc` on Oracle Linux images. The bundle is about 20 MB and has no API key
in it.

## 3. On the VM: install and start

```bash
ssh -i <your-private-key> <user>@<vm-public-ip>
```

```bash
tar -xzf walmart_store_app.tar.gz && cd walmart_store_app && bash setup_vm.sh
```

The script installs Docker, adds swap if the VM is small, opens port 80, asks once for your `OPENROUTER_API_KEY`
(press Enter to skip; the saved answers still work), builds the image (5-10 minutes the first time) and starts the
app. Then open `http://<vm-public-ip>/`.

## Update after a change

Run step 2 again, then on the VM:

```bash
tar -xzf walmart_store_app.tar.gz && cd walmart_store_app && bash setup_vm.sh
```

Answers from live runs on the VM are kept in `walmart_store_app/app/data/agent_outputs_v3_v4_live.json`. A new bundle
replaces that file with the Mac's copy, so copy it back first if you want to keep them:
`scp <user>@<vm-public-ip>:~/walmart_store_app/app/data/agent_outputs_v3_v4_live.json app/data/`

## Useful commands on the VM

| What | Command |
|---|---|
| Is it running? | `sudo docker ps` |
| Logs | `sudo docker logs --tail 100 walmart-store-app` |
| Restart | `sudo docker restart walmart-store-app` |
| Change the API key | edit `walmart_store_app/app/.env`, then restart |
| Stop | `sudo docker rm -f walmart-store-app` |

## Optional: a name and HTTPS

If you point a domain at the VM, Caddy gives you HTTPS with one line. Open port 443 as in step 1, run the script with
`PORT=8080 bash setup_vm.sh`, install Caddy, and put this in `/etc/caddy/Caddyfile`:

```
your.domain.edu {
    reverse_proxy localhost:8080
}
```

## Poster QR code

Point the QR code at `http://<vm-public-ip>/` (or the domain). Test it from a phone on mobile data before printing.
