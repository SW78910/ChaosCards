# ChaosCards
## Overview
Very simple bot to automate checking out on Chaos Cards. At the time of building this worked, but Camoufox (the headless browsers used) has likely changed since then so the code may not run. To add to this, the websites antibot protection will have changed. But at the time of building in early 2025 this worked. 

## Proxies 
This script accepts oxylabs ISP/Resi proxies in the following format -

Normal - 
- http://customer-<USERNAME>:<PASSWORD>@gb-pr.oxylabs.io:20009
- https://customer-<USERNAME>:<PASSWORD>@gb-pr.oxylabs.io:20006
- customer-<USERNAME>:<PASSWORD>@gb-pr.oxylabs.io:20000

Backconnect (recommended) - 
- customer-<USERNAME>-cc-gb-city-london-sessid-0475641456-sesstime-4:<PASSWORD>@pr.oxylabs.io:7777
- http://customer-<USERNAME>-cc-gb-city-london-sessid-0475641461-sesstime-4:<PASSWORD>@pr.oxylabs.io:7777
- https://customer-<USERNAME>-cc-gb-city-london-sessid-0475641459-sesstime-4:<PASSWORD>@pr.oxylabs.io:7777

ISPs - 
- user-<USERNAME>:<PASSWORD>@isp.oxylabs.io:<PORT>
- http://user-<USERNAME>:<PASSWORD>@isp.oxylabs.io:<PORT>
- https://user-<USERNAME>:<PASSWORD>@isp.oxylabs.io:<PORT>

Just load them into the `./accounts/proxies.txt` file, with at least one proxy per email. The recommended for resis is to use UK/London sticky rotating resi backconnect, with session IDs of < 5mins. Generate endpoints via `https://dashboard.oxylabs.io/en/overview/RP/endpoint-generator`. The only issue with this is the memory usage is high. So may have to use ISPs and double them up on different accounts. 

## Emails
Load signup emails into `./accounts/emails.txt`. Have at least one proxy per email (even if you're just duplicating the same resi address).

## Running the script
Prerequisites -
1. Have python3 installed on your computer.
2. Create venv and install `src/requirements.txt` into it. Activate the venv.
3. Install camoufox with `scripts/install_camoufox.sh`.

Then run the script like `scripts/run_program.sh --url "<chaos url>" --concurrency <number of concurrent browsers>`. The concurrency is an optional arg and defaults to 10. But choose what you want. There are other args outlined in the `scripts/run_program.sh` file but realistically the chaos cards URL and concurrency are all you'll likely need to set.

Before running the bash scripts ensure you give yourself permission with `chmod +x <path to script>`. The exact permission commands and exact way to run bash scripts varies depending on your OS, but if you pass this readme to chat gpt it'll give you instructions.

## Future Improvements
This is quite a shit script -
- Could be much cleaner code, more robust, more robust playwright script, better error handling and logging etc.
- Add testing.
- If using headless browsers use a commercial one like Kameleo or Multilogin.
- Ideally move to request calling if can bypass cookies. Haven't looked into this.
