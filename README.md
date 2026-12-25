# ai-crawler-check

Which AI crawlers may read a website, according to its `robots.txt`; plus whether it has an `llms.txt` and structured data.

```
python3 ai_crawler_check.py example.com
python3 ai_crawler_check.py example.com another.com --json
```

No dependencies beyond the Python standard library. Three requests per site: `/`, `/robots.txt` and `/llms.txt`.

## What it reports

For each of 12 AI crawlers (GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, Claude-SearchBot, PerplexityBot, Google-Extended, Applebot-Extended, CCBot, Bytespider, Amazonbot, meta-externalagent):

- **blocked**: the rules that apply to it disallow the whole site
- **allowed (some paths excluded)**: only some paths are disallowed
- **allowed**: nothing applies to it

It follows the robots.txt rule that the most specific `User-agent` group wins, falling back to `*`.

Crawlers that fetch pages to **answer questions** (OAI-SearchBot, ChatGPT-User, Claude-SearchBot, PerplexityBot) are flagged when blocked: blocking them means those assistants may not read or cite the site. Blocking **training** crawlers is a separate, common choice.

## Limits

`robots.txt` is a request, not a lock. Some hosts and firewalls block bots in ways it does not show. `llms.txt` is optional; large studies have found no measurable effect on AI citations so far.

## Study and web version

These rules were used in a study of US small-business websites: https://www.splendorluxedigital.com/research/ai-crawlers/

A web version (no install): https://www.splendorluxedigital.com/ai-crawler-checker/

MIT licensed. By SplendorLuxe Digital.
