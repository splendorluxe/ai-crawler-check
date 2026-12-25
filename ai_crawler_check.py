#!/usr/bin/env python3
"""ai-crawler-check: which AI crawlers may read a website, per its robots.txt; plus llms.txt and structured data.

Usage:  python3 ai_crawler_check.py example.com [more.com ...]   (add --json for machine-readable output)
No dependencies beyond the Python standard library. Three requests per site: /, /robots.txt and /llms.txt.
Same rules as the SplendorLuxe Digital study: https://www.splendorluxedigital.com/research/ai-crawlers/
"""
import json, re, sys, urllib.parse, urllib.request, urllib.error

BOTS = {"GPTBot": "OpenAI training", "OAI-SearchBot": "ChatGPT search", "ChatGPT-User": "ChatGPT browsing",
        "ClaudeBot": "Anthropic training", "Claude-SearchBot": "Claude search", "PerplexityBot": "Perplexity search",
        "Google-Extended": "Gemini training", "Applebot-Extended": "Apple AI training", "CCBot": "Common Crawl",
        "Bytespider": "ByteDance", "Amazonbot": "Amazon", "meta-externalagent": "Meta AI"}
SEARCH = {"OAI-SearchBot", "ChatGPT-User", "Claude-SearchBot", "PerplexityBot"}
UA = "ai-crawler-check/1.0 (+https://github.com/)"


def fetch(url, limit=1_500_000):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, r.read(limit).decode(r.headers.get_content_charset() or "utf-8", "ignore"), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, "", url
    except Exception:
        return 0, "", url


def parse_robots(txt):
    """robots.txt groups → for each bot: 'blocked' (whole site), 'partial' or 'allowed', and whether a rule names it."""
    groups, cur, last = [], None, ""
    for line in txt.splitlines():
        line = re.sub(r"#.*", "", line).strip()
        if ":" not in line:
            continue
        k, v = [x.strip() for x in line.split(":", 1)]
        k = k.lower()
        if k == "user-agent":
            if last != "user-agent" or cur is None:
                groups.append({"ua": [], "dis": [], "allow": []}); cur = len(groups) - 1
            groups[cur]["ua"].append(v.lower())
        elif k in ("disallow", "allow") and cur is not None:
            groups[cur]["dis" if k == "disallow" else "allow"].append(v)
        last = k
    out = {}
    for bot in BOTS:
        b, g, named = bot.lower(), None, False
        for gr in groups:
            if any(ua not in ("*", "") and len(ua) >= 3 and ua in b for ua in gr["ua"]):
                g, named = gr, True; break
        if g is None:
            g = next((gr for gr in groups if "*" in gr["ua"]), None)
        state = "allowed"
        if g:
            dis = [d for d in g["dis"] if d]
            root = "/" in dis or "/*" in dis
            state = "blocked" if root and "/" not in g["allow"] else ("partial" if dis else "allowed")
        out[bot] = {"state": state, "named": named}
    return out


def check(site):
    domain = re.sub(r"^https?://", "", site.strip().lower()).split("/")[0].removeprefix("www.")
    code, home, final = fetch(f"https://{domain}/")
    if code != 200:
        code, home, final = fetch(f"https://www.{domain}/")
    if code != 200:
        return {"site": domain, "ok": False, "error": f"home page did not open ({code})"}
    root = "https://" + urllib.parse.urlparse(final).netloc
    rc, robots, _ = fetch(root + "/robots.txt", 300_000)
    robots_ok = rc == 200 and "<html" not in robots[:300].lower()
    lc, llms, _ = fetch(root + "/llms.txt", 200_000)
    has_llms = lc == 200 and len(llms.strip()) > 20 and "<html" not in llms[:400].lower() and "<!doctype" not in llms[:400].lower()
    types = set()
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', home, re.S | re.I):
        for t in re.findall(r'"@type"\s*:\s*(\[[^\]]*\]|"[^"]+")', block):
            try:
                v = json.loads(t)
                types.update([v] if isinstance(v, str) else [x for x in v if isinstance(x, str)])
            except ValueError:
                pass
    return {"site": domain, "ok": True, "robots_txt": robots_ok, "bots": parse_robots(robots if robots_ok else ""),
            "llms_txt": has_llms, "schema_types": sorted(types)}


def show(r):
    if not r["ok"]:
        print(f"\n{r['site']}: {r['error']}"); return
    print(f"\n{r['site']}  (robots.txt: {'yes' if r['robots_txt'] else 'none'}, llms.txt: {'yes' if r['llms_txt'] else 'no'}, "
          f"structured data: {', '.join(r['schema_types']) or 'none'})")
    for bot, who in BOTS.items():
        s = r["bots"][bot]["state"]
        label = {"blocked": "BLOCKED", "partial": "allowed (some paths excluded)", "allowed": "allowed"}[s]
        print(f"  {bot:<20} {who:<20} {label}{'   <- answers questions' if bot in SEARCH and s == 'blocked' else ''}")


if __name__ == "__main__":

    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__); sys.exit(1)
    results = [check(a) for a in args]
    if "--json" in sys.argv:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            show(r)
