# BountyBotie 🤖

```
    ╔═══════════════════════════════════╗
    ║                                   ║
    ║     ╭─────────────────────────╮   ║
    ║     │  🤖 BOUNTYBOTIE 🤖    │   ║
    ║     │                       │   ║
    ║     │  Subdomain Hunter     │   ║
    ║     │  Multi-Tool Edition   │   ║
    ║     ╰─────────────────────────╯   ║
    ║                                   ║
    ║   ⚡ Fast  🎯 Accurate  💪 Powerful   ║
    ║                                   ║
    ╚═══════════════════════════════════╝
```

**Standalone Multi-Tool Subdomain Enumeration with Real-Time Output**

Combine **4 powerful subdomain enumeration tools** in one script:
- **Subfinder** (active + recursive)
- **Assetfinder** (all sources)
- **Amass** (active + brute force, 120min max)
- **BBOT** (subdomain-enum preset)

## Features

✅ **Sequential Execution** - Tools run one at a time  
✅ **Real-Time Output** - See tool output as it happens  
✅ **Interrupt & Save** - Press Ctrl+C during amass to stop and save results  
✅ **Wildcard Filter** - Keep only one `*.domain` entry  
✅ **Flexible Output** - Individual tool files + combined unique list  
✅ **Verbose/Silent Modes** - Control output level  
✅ **Standalone** - No Claude Code required, run directly from terminal  

## Installation

### Requirements
- Python 3.7+
- Installed tools: `subfinder`, `assetfinder`, `amass`, `bbot`

### Setup
```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/BountyBotie.git
cd BountyBotie

# Make executable
chmod +x bountybotie.py

# Run
python3 bountybotie.py example.com
```

## Usage

### Basic
```bash
# Default verbose mode
python3 bountybotie.py brokencrystals.com

# Silent mode (minimal output)
python3 bountybotie.py brokencrystals.com -s

# Verbose mode (all details)
python3 bountybotie.py brokencrystals.com -v
```

### Advanced
```bash
# With wildcard filter
python3 bountybotie.py brokencrystals.com -w

# Custom output directory
python3 bountybotie.py brokencrystals.com -o /custom/path

# Combine options
python3 bountybotie.py brokencrystals.com -w -v -o results/
```

## Features in Detail

### Real-Time Output
Watch tool output stream live to your terminal:
```
[1/4] === SUBFINDER ===
$ subfinder -d brokencrystals.com -all -silent -recursive

api.brokencrystals.com
auth.brokencrystals.com
... (live streaming)
```

### Interrupt & Save (Amass)
Press `Ctrl+C` during amass to:
- Stop the tool gracefully
- Save collected results
- Choose to continue with next tool or stop

```
[3/4] === AMASS ===
... (running)
^C
⏹ Amass interrupted by user
📊 Saved 245 subdomains collected so far

Continue with next tool (bbot)? [y/n]: y
```

### Wildcard Filtering
Remove duplicate wildcard entries, keep only one:
```bash
# Before: test1.domain, test2.domain, prod.domain (100+ similar)
# After:  *.domain (single entry)
python3 bountybotie.py example.com -w
```

### Output Files

```
recon/example.com/
├── subdomains_subfinder.txt      ← Tool 1 results
├── subdomains_assetfinder.txt    ← Tool 2 results
├── subdomains_amass.txt          ← Tool 3 results
├── subdomains_bbot.txt           ← Tool 4 results
├── subdomains_combined.txt       ← All unique merged
├── subdomains_by_tool.json       ← Structured data
├── subdomain_enumeration_report.md
└── execution.log
```

## Command-Line Options

```
usage: bountybotie.py [-h] [-s] [-v] [-o OUTPUT] [-w] target

Subdomain Enumeration - Real-time tool output

positional arguments:
  target                Target domain

optional arguments:
  -h, --help            Show help message
  -s, --silent          Silent mode (minimal output)
  -v, --verbose         Verbose mode (show all details)
  -o, --output OUTPUT   Output directory (default: recon)
  -w, --wildcard-filter Filter wildcard DNS - keep only one *.domain entry
```

## Examples

### Hunt a target completely
```bash
python3 bountybotie.py hacker.com -v
# Runs: subfinder → assetfinder → amass (120min) → bbot
# Output: recon/hacker.com/subdomains_combined.txt
```

### Quick scan with wildcard cleanup
```bash
python3 bountybotie.py example.com -w -s
# Silent mode, clean wildcards, no verbose output
```

### Save to custom location
```bash
python3 bountybotie.py target.com -o /data/reconnaissance/
# Results saved to: /data/reconnaissance/target.com/
```

## How It Works

1. **Subfinder** - Searches 14+ sources for subdomains
2. **Assetfinder** - Checks certificate transparency, Shodan
3. **Amass** - Active enumeration with DNS brute-forcing (up to 120min)
4. **BBOT** - Reconnaissance with subdomain-enum preset

All results are:
- Merged for unique entries
- Saved individually per tool
- Deduplicated
- Optionally filtered (wildcard)

## Requirements

Install subdomain enumeration tools:
```bash
# Using package managers or from source
# Subfinder
go install -v github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest

# Assetfinder
go install -v github.com/tomnomnom/assetfinder@latest

# Amass
go install -v github.com/OWASP/Amass/v3/...@master

# BBOT
pip install bbot
```

## Features Roadmap

- [ ] Port scanning integration
- [ ] HTTP probing for live hosts
- [ ] Screenshot capability
- [ ] Vulnerability scanning (Nuclei)
- [ ] Database storage option
- [ ] API mode

## License

MIT License - See LICENSE file

## Contributing

Pull requests welcome! Please:
1. Fork the repo
2. Create a feature branch
3. Add tests if applicable
4. Submit PR with description

## Author

Created with ❤️ for bug bounty hunters

## Support

Issues? Questions? Open a GitHub issue!

---

**BountyBotie** - Making subdomain enumeration simple, fast, and powerful.
