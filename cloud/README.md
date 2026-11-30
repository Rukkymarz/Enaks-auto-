# Business Hub: Cloud Kit (n8n + free AI + social scheduler)

Moves n8n off the PC to a free Oracle Cloud server. FreeLLMAPI runs beside it on a private network. All 12 workflows are included and arrive switched OFF.

| Included | |
|---|---|
| `docker-compose.yml` | n8n 2.48.6 + FreeLLMAPI (private) + Caddy (automatic HTTPS), with the same hardening as the PC |
| `install.sh` | One command: Docker, firewall, secrets, start, import |
| `backup.sh` | Nightly workflow export, keeps 14 days |
| `import/` | 11 Express ECC workflows + LinkedIn EMR engine |
| `postiz/` | Postiz, an open-source social scheduler (LinkedIn, Facebook, Instagram, TikTok, YouTube, Pinterest), with your own login |

## What runs on the server
| Address | Service | Key needed? |
|---|---|---|
| `n8n.<ip>.sslip.io` | n8n automations | No |
| `chat.<ip>.sslip.io` | Open WebUI: a ChatGPT-style chat for you and Christine | No. It uses the local Qwen 2.5 7B model (free, on the server) and FreeLLMAPI (free tiers) |
| `social.<ip>.sslip.io` | Postiz post scheduler | Each platform needs a free developer app (LinkedIn, Meta and so on) before it can post |
| (private) | FreeLLMAPI, Ollama | Never exposed to the internet |

The local model is CPU-only, roughly the speed of slow typing. Use it for drafts and bulk work, and use Claude for hard thinking.

## You: create the server (about 20 min)
1. Sign up at **oracle.com/cloud/free**. It asks for a card to verify identity; the Always Free tier isn't charged.
2. Go to Compute → Instances → Create: **Ubuntu 24.04**, shape **VM.Standard.A1.Flex, 4 OCPU / 24 GB** (the full free allowance, needed for the AI model and the social scheduler), boot volume **100 GB**. Download the SSH key.
   - If it says "Out of capacity", retry later or pick another availability domain.
3. Go to Networking → your VCN → Security List → add Ingress rules for TCP **80** and **443** from `0.0.0.0/0`.
4. Send Claude the **public IP**.

## Install (about 5 min)
From your PC (PowerShell), in the folder holding this kit and the key:
```
scp -i key.pem -r n8n-cloud ubuntu@<IP>:~
ssh -i key.pem ubuntu@<IP>
cd n8n-cloud && bash install.sh
```
Press Enter to accept the free `n8n.<ip>.sslip.io` hostname. **Copy `.env` somewhere safe** when the script tells you to.

## Credentials to re-enter (never copied from the PC)
| Credential | Used by | Notes |
|---|---|---|
| OpenAI API → **FreeLLMAPI** | 7 workflows | Base URL `http://freellmapi:3001/v1`; the API key comes from the FreeLLMAPI dashboard |
| SMTP + IMAP (Gmail app password) | outreach-2, reply triage, website quotes, SAM.gov, LinkedIn | support@ via Gmail |
| HubSpot app token | 4 HubSpot workflows | Private app token |
| SAM.gov API key (query auth) | hubspot-3-samgov-bids | |
| Apollo key | outreach-1 | Scoped key, not the master key |
| Gmail / Google Sheets / Calendar OAuth | 4 workflows | Add redirect `https://<host>/rest/oauth2-credential/callback` in Google Cloud |
| LinkedIn OAuth | LinkedIn EMR engine | Same redirect URL in the LinkedIn developer app |

FreeLLMAPI provider keys: from your PC run `ssh -i key.pem -L 3001:127.0.0.1:3001 ubuntu@<IP>`, open http://localhost:3001, enter the setup code, and re-add the provider keys.

## Turn-on order (one at a time, test each)
1. lead-intake-ai-scoring (tests FreeLLMAPI end to end)
2. hubspot-1-website-quotes
3. hubspot-2-reply-triage
4. outreach-1-lead-finder-apollo, then outreach-2-send-approved (you approve every batch; 20/day)
5. hubspot-3-samgov-bids
6. LinkedIn EMR engine (approve before posting)
7. The rest as needed

## Backups
```
(crontab -l 2>/dev/null; echo "0 4 * * * cd ~/n8n-cloud && bash backup.sh") | crontab -
```
Free VMs can be reclaimed. With `.env` plus the backups folder, you can rebuild on a new VM in about 10 minutes.
