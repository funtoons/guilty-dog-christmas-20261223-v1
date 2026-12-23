# Caught Red-Pawed: The Guilty Dog Christmas Picture

![make.fun bounty](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d.svg)
![rank](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/funtoons/guilty-dog-christmas-20261223-v1/rank.svg)
![reward](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/funtoons/guilty-dog-christmas-20261223-v1/reward.svg)

A dog sits formally at the head of the Christmas table, bow tie on, napkin
tucked in, fork and knife held ready as if politely waiting for dinner to be
served. In front of him: a picked-clean turkey skeleton in a pool of gravy.
Gravy is smeared on his muzzle and bib, gravy paw prints march across the
tablecloth, a drumstick peeks out from behind his back, and his eyes slide
sideways under raised brows: "WHO, ME?"

`main.py` is stdlib-only: it draws flat-vector shapes into a 2x supersampled
buffer, box-downscales to 1024x1024, and writes `/output/entry.png` with a
hand-rolled PNG encoder (struct + zlib). Deterministic and offline.

Run: `python3 -P -s main.py`
