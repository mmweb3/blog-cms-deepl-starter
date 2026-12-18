---
title: "Can you do AEO in-house? The full checklist for crypto projects"
seo_title: "Can You Do AEO In-House? A Checklist for Crypto Projects"
description: >-
  Can a crypto team run AEO in-house? The full checklist: AI questions to test,
  CoinGecko and DefiLlama fixes, crawler checks and how often to repeat it.
date: 2026-12-16
updated: 2026-12-16
author: Oleksii Sorokin
draft: false
cover: /img/aeo-in-house-crypto-title.webp
cover_alt: >-
  "Can you do AEO in-house? The crypto checklist" next to an AEO to-do list for
  an in-house team: find where AI gets your TVL, fix CoinGecko and DefiLlama
  pages, unblock AI crawlers, get into "best DeFi" lists, repeat every month.
pictures:
  - image: /img/aeo-in-house-crypto-explainer.webp
    alt: >-
      The eight steps of in-house AEO for a crypto project: questions, testing in
      five AI assistants, finding sources, fixing listings, fixing your site,
      getting cited, checking for name confusion with forks, and tracking. Repeat
      every month and after every model update and release.
tldr: >-
  Yes, a crypto team can run AEO in-house. The work is not hard, but there is a
  lot of it and it never ends: testing the questions users ask AI before they
  deposit, fixing the aggregator pages AI takes its numbers from, getting into the
  articles and threads AI cites, keeping crawlers unblocked, and repeating
  everything after each model update and each product release.
video: https://www.youtube.com/watch?v=6txvM7uaay8
video_title: Can You Do AEO In-House? A Checklist for Crypto Projects
video_description: >-
  Eight steps to get a crypto project named by ChatGPT, Claude, Gemini,
  Perplexity and Google AI, and why the work never stops.
video_date: 2026-12-16
faq:
  - q: Can a crypto project do AEO without an agency?
    a: >-
      Yes. Everything in this checklist can be done by a marketer and a developer
      on the team. The hard part is keeping it going every month, not any single
      step.
  - q: Where does ChatGPT get TVL and token numbers for crypto projects?
    a: >-
      Mostly from data sites such as DefiLlama, CoinGecko and CoinMarketCap, from
      block explorers and from articles that quote them. A project's own website is
      often not the source, so an outdated number on an aggregator gets repeated.
  - q: How often should a crypto project re-check AI answers?
    a: >-
      At least monthly, and again after every major model update and every product
      release, because the answers and your own numbers both change.
  - q: Which AI assistants should a crypto project test?
    a: >-
      ChatGPT, Claude, Gemini, Perplexity and Google AI Overviews / AI Mode. Each
      one picks sources differently, so being named in one says little about the
      others.
---
"We'll just handle AEO in-house."

I hear this from crypto teams a lot, and it's a reasonable call. Nothing in answer engine optimisation needs secret tools. But it helps to see the whole job before you decide. Here it is, in the order I'd do it.

## 1. Find the questions people ask before they deposit

Start with the questions a real user asks an AI assistant right before they pick a protocol, a wallet or an exchange. Not the keywords your SEO tool suggests. Typical ones:

- "Is [project] safe?"
- "Best yield for USDC on [chain]"
- "[project] vs [competitor]"
- "When is the [token] unlock?"
- "How do I bridge to [chain]?"

Pull them from your Discord and Telegram support channels, from Reddit and from the questions your BD team gets on calls. Aim for 30 to 50.

## 2. Ask them in every assistant, several times

Ask each question in ChatGPT, Claude, Gemini, Perplexity and Google AI. Use a logged-out window or a temporary chat, because a logged-in assistant remembers you.

Run each question three to five times. The list of projects changes from run to run, so one answer tells you very little. Write down who got named, in what position, and which pages were cited.

## 3. Check where the numbers come from

This is where crypto is different from most industries. When an AI talks about a protocol's size or safety, it usually takes the numbers from DefiLlama, CoinGecko, CoinMarketCap, the block explorer or an article that quoted them months ago. Your own site is often not in the sources at all.

So for every number the AI quotes about you (TVL, chains, audits, token supply, launch date), find the page it came from and check whether it's still true.

## 4. Fix the pages you don't own

Go through your listings:

- CoinGecko and CoinMarketCap: description, links, chains, contract addresses.
- DefiLlama: TVL methodology, chains, audits, category.
- Block explorer token page: verified contract, logo, website, socials.
- GitHub: an up-to-date README that says what the project is.

Use the same one-sentence description of the project everywhere, word for word. When the sources disagree, AI picks one at random or hedges, and neither helps you.

## 5. Make your own site readable

Check that `robots.txt` and your Cloudflare settings don't block GPTBot, OAI-SearchBot, ClaudeBot, PerplexityBot or Google-Extended. Some Cloudflare bot settings block AI crawlers by default.

Then open your key pages with JavaScript turned off. Many dApp sites show an empty page without it, and a lot of AI crawlers read only the raw HTML. Your docs should answer "what is this?", "is it safe?" and "how do I start?" in the first lines of a page, in plain text. Audits should be listed on a normal web page, not only as a PDF.

## 6. Get into the sources AI already cites

From step 2 you'll have a list of pages that keep coming up: "best DeFi protocols on [chain]" articles, comparison sites, Reddit threads, YouTube videos. Those are your targets.

- For list articles, write to the author with something useful: fresh data, a correction, an honest comparison.
- For Reddit, answer in the threads that get cited, as yourself, from a real account.
- For comparisons, publish your own honest "[project] vs [competitor]" pages that say where the other one wins too.

## 7. Watch for name collisions

Crypto has a lot of forks, dead projects and tokens with the same ticker. Check whether AI mixes you up with any of them. If it does, the fix is usually more consistent descriptions (step 4) and a clear "not to be confused with" line in your docs.

## 8. Track it and repeat

Keep one sheet: question, assistant, date, who was named, your position, cited sources. Then rerun the same questions:

- every month,
- after every major model update,
- after every release that changes your numbers (new chain, v2, token event).

Compare against your first run. That's the only way to know what worked.

## So, in-house or not?

If someone on the team can spend a few days a month on this and has access to your listings, docs and site, you can do it in-house. Start with steps 1 to 3: they cost nothing and show you where you stand.

To run the first check faster, use our free, open-source [Web3 AEO Checker](/free-aeo-skill/) for Claude. It tests crawler access, your CoinGecko, DefiLlama and explorer footprint, and a set of real buyer questions, and gives you a one-page report.

If you'd rather hand the whole thing over, [book a call](https://calendly.com/oleksii_sorokin/30min) and we'll talk it through.
