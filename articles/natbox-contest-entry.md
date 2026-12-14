# No card, no IPv4 route, still interested: evaluating natbox from a Chinese home lab

*Written for the natbox contest (entries 1–15 December 2026). The ten best entries win a Box for a year, and every other accepted entry gets a free month. I have not received a server or credit from natbox yet, and this post will stay online for at least three months after 20 December 2026, as the contest requires.*

I run a small home lab in Xi'an, China: a mini-PC with Proxmox, OPNsense as the main router, an OpenWrt bypass gateway for policy routing, and a NAS for storage. What I have been looking for is a small overseas Linux box I can actually obtain. That last part is the hard part. Oracle, AWS, Google Cloud and Azure all want a credit card I do not have. Several "free VPS" offers I checked this month turned out to need a card, a business licence, a Discord account with stock nobody could verify, or terms that banned the private use I had in mind.

natbox is the first offer in that search whose terms I could read end to end and still take seriously. This is an evaluation from the outside, not a review of a running server — I do not have one yet — so I will separate what natbox states, what I verified on its own pages in December 2026, and what I still cannot know until I have a box.

## What natbox actually offers

The free trial is a small NAT VPS in Europe: 256 MB RAM, half a shared core, 3 GB SSD, five forwarded IPv4 ports (TCP and UDP, the first for SSH), a routed /80 of IPv6, and 100 GB of traffic for one month. Registration needs an email address, and the site says plainly that no payment details are needed because the trial is not renewed. The contest prize, a Box for twelve months, is a real step up: 1 GB RAM, one shared core, 10 GB SSD, twenty IPv4 ports, the same routed /80, and 500 GB of traffic a month.

Two terms matter more to me than the specs. First, the FAQ explicitly allows a private VPN for yourself and your household, with WireGuard offered as a one-click app, while banning public proxies and public VPN services. That distinction is exactly the line I need: a private tunnel for my own phone is allowed, reselling access is not. Second, the limits are stated instead of hidden. It is an LXC container, so no custom kernel or kernel modules, and the free tier has no Docker. The IPv4 address is shared, so you get a port block, not standard ports. For a personal WireGuard endpoint, an uptime monitor, or a small backup relay, none of that is a problem. For anything that needs a dedicated IPv4 or kernel control, it is the wrong product, and natbox more or less says so.

## The catch, stated by natbox itself

Here is the part most contest entries would bury, and the reason I trust this provider more than the others I checked: natbox publishes a page about connecting from China, and it says its servers' IPv4 addresses have been filtered from mainland China since 17–19 November 2026 — ping works, connections do not — leaving IPv6, the browser console, or Cloudflare-fronted websites as the working paths.

For my network that is a real constraint, not a footnote. My bypass gateway currently runs with IPv6 switched off, deliberately, to keep routing predictable. A natbox server would therefore not be reachable from home over IPv4 at all, and using it properly means first proving an IPv6 path from my LAN to a European /80, then deciding which traffic is allowed to use it. Anyone in China who reads only the headline specs and expects a normal SSH login on day one is going to be disappointed. Anyone who reads the China page first knows exactly what they are signing up for. I would rather a provider tell me this before I register than discover it after.

The second catch is scarcity. Free trial slots are released in small drops announced in the Telegram channel @natboxio about ten minutes ahead, with a claim code shown as an image, and recent batches of one or two slots have gone in about a minute. That system is fairer than letting scripts take everything, but it does mean "free trial" mostly means "free if you are watching at the right minute." The contest is, for me, the more honest route in: write something useful, get judged on it, and either win a year or earn a month.

## What I would do with a Box

If I win a year, the deployment is already planned, in this order:

1. Prove the IPv6 path first. SSH over IPv6 from home, measure latency to Europe over a few evenings, and only then build anything on top. If IPv6 from my ISP is unstable, the box becomes a monitoring and backup node reached through the browser console, and I will say so in an update.
2. Private WireGuard for my own phone and laptop, on a forwarded port, with no public proxying. This is the use the FAQ explicitly permits, and it is the whole point of wanting an overseas box.
3. A small uptime and DNS monitor watching my home services from outside, so I learn about an outage from the box instead of from my family.
4. An off-site relay for small encrypted backups of router and NAS configuration — 10 GB is plenty for configs, and configs are what I would actually miss.

What I would not do: host anything public-facing that needs standard ports, run Docker workloads the free tier excludes, or treat a shared-IPv4 NAT box as a substitute for a dedicated server. Matching the job to the product is most of home-lab reliability.

## Three suggestions

First, offer the drop claim code as text after some verification step, not only as an image. An image code is hard on screen-reader users and on anyone copying from a phone under time pressure, and the one-minute window punishes exactly the people the anti-script measure is meant to protect.

Second, put the China connectivity status on the trial and pricing pages, not only on a dedicated page. A short line — "IPv4 currently filtered from mainland China; IPv6 works" — would save Chinese users a failed first login and save support the tickets.

Third, a restock email list for people who miss drops. Watching a Telegram channel at the right minute is a reasonable anti-bot tool, but an email when a batch is scheduled would widen the pool beyond people who can stare at a channel all day.

## Verdict

natbox is not the biggest free offer I found this month; it is the most legible one. No card, terms that permit the private use I want, limits stated up front, and a connectivity problem disclosed on its own website instead of hidden. The IPv4 filtering from China is a genuine obstacle for my network, and the trial drops are genuinely hard to catch. But a provider that tells you both of those things before you sign up is one I am willing to build on — starting with an IPv6 test the day a box lands.

Links: contest https://natbox.io/contest · natbox https://natbox.io/
