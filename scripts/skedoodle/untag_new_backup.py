"""Back up (and later verify) the tags of every prod setup tagged "new", before Skedoodle's launch
replaced them as the one "new" game (Ankit, 2026-12-02).

  python3 untag_new_backup.py backup   -> prod_new_tags_backup_20261202.json  {id: {name, type, tags, updatedAt}}
  python3 untag_new_backup.py verify   -> each setup now has its old tags minus "new", nothing else changed

Reads only id/name/type/tags/updatedAt from each GET; never prints or stores a whole setup
(the response carries private account fields).
"""
import json, os, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BACKUP = os.path.join(HERE, "prod_new_tags_backup_20261202.json")
IDS = """93f22bc9-03f4-4530-b901-861e78355684 066d79ff-731a-4e1f-b0e1-f28a65fc444b 1a26ae96-5a5e-4e63-8ccd-d50f56939e76
f0a656cd-9510-4eab-80c6-c15a47699304 e908eb8f-da35-44f8-8f2d-33797de4cc7e 00581e4f-51ef-47be-8b2b-4eb9d8b61d39
2c274ab7-fff5-401f-879a-077871a86e74 172e9f6d-0169-443e-9462-6c1323d25180 83691a29-ff19-4452-83b2-f07d65d06987
2fea7f26-5964-42cc-b5ea-1bd937abb3cc 61f46133-625a-4732-825e-35cd0f5b15d1 0b819fe1-93d9-48db-abbf-a7d8090f2549
46d8381e-ef54-4fa5-912d-d875d57e83cd 6d8b063e-8d42-4d98-8b04-10512914fa7d d01fe5a7-b6de-473c-9fd4-c355c4e0db57
f426fda0-4ba9-4a49-a31c-444426cd523a 6d9bb95c-52b2-45e2-9f7e-c2f71cdb79c0 0cb6b1a4-bb2d-4ff4-8abc-bfa7443d8b89
f7408615-6f29-4764-a5f9-6bc0ad13c578 dea8cff7-567b-498f-b780-0877e2568ee9 164a2177-8ddf-4c51-a382-9d82222044a4
49f678e3-513b-460a-a7e6-36e02e0fb07f cc5fd69a-63c9-48eb-8c94-336f41bd9fa4 b3b21839-7df2-42d3-adb9-cc6a12e73a3f
3a5bf2b2-6f04-4444-8a90-aa5911b5fc7b c176fe4c-1f05-4e61-b8b8-6b50af8462ab 60dd4293-4cbf-4a01-bf76-20884f662652
4a2e87c3-6261-4c7a-8406-7e68785b4809 1e0f01a4-08b7-4293-a1d9-646b10028c30 c691fc35-32a3-421c-b75e-6116e4246866
7ade4981-0cbf-4568-897a-2d46ad71b4be 8fff05da-74d1-4f82-862f-06f124003947 b5a57d03-a785-4558-a820-d74c493ef3c5
febb762c-1578-4919-a4e3-068cc1a78058""".split()
# fields a tags-only PATCH must leave untouched
SAME = ("name", "type", "banner", "description", "rules", "url", "raw", "quickRules", "allowParallelGames", "settings")


def get(i):
    return json.load(urllib.request.urlopen(f"https://try.ludio.gg/api/setup/{i}"))


assert len(IDS) == len(set(IDS)) == 34
if sys.argv[1] == "backup":
    out, snap = {}, {}
    for i in IDS:
        d = get(i)
        out[i] = {"name": d["name"], "type": d["type"], "tags": d["tags"], "updatedAt": d["updatedAt"]}
        snap[i] = {k: d.get(k) for k in SAME}
        assert "new" in d["tags"], (i, d["name"])
    json.dump(out, open(BACKUP, "w"), indent=1)
    json.dump(snap, open(os.path.join(HERE, ".untag_snapshot.json"), "w"))   # local only, for verify (not committed)
    print("backed up", len(out), "->", BACKUP)
else:
    old = json.load(open(BACKUP))
    snap = json.load(open(os.path.join(HERE, ".untag_snapshot.json")))
    bad = 0
    for i in IDS:
        d = get(i)
        want = [t for t in old[i]["tags"] if t != "new"]
        others = all(d.get(k) == snap[i][k] for k in SAME)
        ok = d["tags"] == want and others
        bad += not ok
        if not ok:
            print("PROBLEM", i[:8], old[i]["name"], d["tags"], "others unchanged:", others)
    print(f"{len(IDS) - bad}/{len(IDS)} correct: 'new' removed, other tags kept, every other field unchanged")
