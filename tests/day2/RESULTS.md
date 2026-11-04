# Day 2 test: can Muse Spark's web search read Facebook groups? (26 Oct 2026, late)

Script: `muse_facebook_search.py` (Muse Spark 1.3, Responses API, `web_search` tool).

**Answer: no.** Muse Spark said it "cannot read posts inside Facebook groups": Facebook shows nothing without a
login and membership. It only sees public pages that mention the groups.

Useful for the Impact story (reported sizes, from public pages, not checked on Facebook):
- Memories of Northampton Past: "over 32,700" members (memoriesofnorthamptonpast.blogspot.com).
- Northampton Photos & Social History: "over 14,300" members (FamilySearch wiki, Northamptonshire Societies).

Cost: about 604,000 input tokens (441,000 cached) + 5,500 output. Under about $0.80 of the $150 credit. Web search
pulls whole pages into the model, so it is expensive: use it sparingly. A second run was started by mistake and
stopped within a second; it may have been billed too.

Rights do not change even if a model could read the posts: each post belongs to its writer.
