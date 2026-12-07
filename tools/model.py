"""Sticker sheet optimizer for Unfinity sticker cards (Commander lens).

Rules modelled (Unfinity release notes / CR 123):
- Constructed/Commander: bring >= 10 unique sticker sheets; 3 are chosen at random each game.
- Name & art stickers cost 0 tickets. Ability and P/T stickers cost 2-6 tickets.
- Only the top P/T sticker counts; ability stickers are additive.
- Name stickers on each sheet are the three parts of the sheet's own name.
"""
import itertools, json, re

# ---------------------------------------------------------------------------
# Sheet data: (collector#, name, [(cost, text, commander_score)] x2 abilities, [(cost, P, T)] x2)
# commander_score: 0-10 value of the ability on a good creature in a Commander game.
# ---------------------------------------------------------------------------
RAW = open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'sheets_raw.txt')).read().strip().splitlines()

ABILITY_SCORES = {  # by sheet number -> (score for ability 1, score for ability 2)
    23: (2, 5), 7: (5, 5), 15: (3, 6), 28: (4, 6), 22: (3, 6), 14: (2, 6), 21: (2, 5),
    1: (4, 6), 46: (5, 5), 19: (4, 7), 24: (3, 5), 32: (3, 6), 25: (2, 7), 17: (2, 5),
    8: (7, 3), 20: (3, 4), 5: (3, 6), 11: (3, 2), 12: (1, 2), 3: (3, 5), 41: (3, 2),
    18: (3, 5), 30: (4, 5), 33: (1, 3), 34: (4, 4), 9: (2, 7), 26: (2, 8), 29: (2, 3),
    10: (2, 5), 27: (1, 4), 37: (5, 2), 16: (3, 4), 44: (3, 3), 2: (4, 6), 36: (4, 2),
    45: (6, 4), 39: (1, 4), 38: (8, 2), 13: (3, 7), 47: (1, 5), 4: (3, 6), 43: (1, 4),
    42: (2, 4), 48: (4, 3), 40: (3, 2), 31: (3, 4), 35: (2, 7), 6: (2, 7),
}
# Short Commander rationale for the strongest stickers (shown on the site)
NOTES = {
    (38, 0): 'Mana rock on any permanent - noncreatures have no summoning sickness',
    (8, 0): 'Two colorless mana on any permanent for 2 tickets',
    (45, 0): 'Two mana for creature spells on any permanent',
    (26, 1): 'Card draw for every instant/sorcery, works on noncreatures',
    (19, 1): 'Untap a mana rock, land creature or your commander',
    (13, 1): 'Indestructible commander',
    (9, 1): 'Double strike - huge with commander damage',
    (25, 1): 'Removal when the stickered permanent dies',
    (35, 1): 'Five 1/1 tokens when it leaves - works on any permanent',
    (6, 1): 'Card draw equal to combat damage',
    (5, 1): 'Hexproof protects your commander',
    (4, 1): 'Shadow is near-unblockable in Commander',
    (14, 1): 'Artifact/enchantment removal on leave',
    (28, 1): 'Turns any permanent into a 13/13 on creature ETB',
    (22, 1): 'Repeatable pinger',
    (32, 1): '2 damage per creature ETB',
    (21, 1): 'Seven tickets back when it dies - fuels more stickers',
    (1, 1): 'Recastable from graveyard',
    (15, 1): 'Deathtouch + lifelink',
    (2, 1): 'Token engine on combat damage',
    (37, 0): 'Ward 2 for 2 tickets',
    (3, 1): 'Persist',
    (18, 1): 'Undying',
    (7, 0): 'Sac for two cards',
    (46, 0): 'Flashback any spell from graveyard',
}

def parse_sheet(line):
    num, name, body = line.split('|', 2)
    parts = [p.strip() for p in body.split(';;')]
    abil, pts = [], []
    for p in parts:
        stars, txt = p.split(' — ', 1)
        cost = stars.count('*')
        txt = txt.replace('you get *.', 'you get a ticket.').replace('seven *', 'seven tickets')
        m = re.fullmatch(r'(\d+)/(\d+)', txt)
        if m:
            pts.append({'cost': cost, 'p': int(m[1]), 't': int(m[2])})
        else:
            abil.append({'cost': cost, 'text': txt})
    num = int(num)
    for i, a in enumerate(abil):
        a['score'] = ABILITY_SCORES[num][i]
        a['note'] = NOTES.get((num, i), '')
    names = ['Ancestral', 'Hot Dog', 'Minotaur'] if name == 'Ancestral Hot Dog Minotaur' else name.split(' ')
    assert len(names) == 3, name
    return {'id': num, 'name': name, 'names': names, 'abilities': abil, 'pts': pts}

SHEETS = [parse_sheet(l) for l in RAW]
SHEETS.sort(key=lambda s: s['id'])
assert len(SHEETS) == 48

# ---------------------------------------------------------------------------
# Value functions
# ---------------------------------------------------------------------------
TICKET_TAX = 0.15  # small opportunity cost per ticket spent

def pt_value_generic(p, t, base=(3, 3)):
    """Value of a P/T sticker on a typical ~3/3 target (only upside counts)."""
    return max(0, p - base[0]) * 0.8 + max(0, t - base[1]) * 0.4

def letters(s):
    return re.sub(r'[^a-z]', '', s.lower())

def uniq_vowels(s):
    # Unfinity reminder text: "The vowels are A, E, I, O, U, and Y."
    return len(set(letters(s)) & set('aeiouy'))

# Rough share of Commander-relevant creature names starting with each letter
INITIAL_FREQ = {c: f for c, f in zip('SCTGBDAMRPKVWEFHLONIZUJQYX',
                [11, 8, 7, 7, 7, 6, 6, 6, 5, 5, 4, 4, 4, 3, 3, 3, 3, 2, 2, 2, 1, 1, 1, 0.5, 0.5, 0.3])}

def options(sheet, prof, budget):
    """All sticker placements this card could make from one sheet -> list of values."""
    vals = []
    kinds = prof['kinds']
    if 'ability' in kinds:
        for a in sheet['abilities']:
            limit = prof.get('free_limit')
            if limit is not None:
                if a['cost'] <= limit:
                    vals.append(a['score'] * prof.get('ability_mult', 1) + prof.get('ability_bonus', 0))
            elif a['cost'] <= budget:
                v = a['score'] * prof.get('ability_mult', 1) + prof.get('ability_bonus', 0)
                vals.append(v - TICKET_TAX * a['cost'])
    if 'pt' in kinds:
        for p in sheet['pts']:
            if p['cost'] <= budget:
                v = prof.get('pt_fn', pt_value_generic)(p['p'], p['t'])
                vals.append(v - TICKET_TAX * p['cost'])
    if 'name' in kinds and prof.get('name_fn'):
        for n in sheet['names']:
            vals.append(prof['name_fn'](n))
    return vals

def hand_value(hand, prof, budget):
    vals = sorted((v for s in hand for v in options(s, prof, budget)), reverse=True)
    k = prof.get('k', 1)
    if prof.get('pair_fn'):
        return prof['pair_fn'](hand)
    return sum(vals[:k]) if vals else 0.0

GENERAL = {'kinds': {'ability', 'pt'}, 'k': 1}

def general_strength(sheet, budget=4):
    """Deck-wide tie-breaker: how good a sheet is for a generic sticker deck."""
    return max(options(sheet, GENERAL, budget) or [0])

def expected(sel, prof, budget):
    combos = list(itertools.combinations(sel, 3))
    return sum(hand_value(c, prof, budget) for c in combos) / len(combos)

def optimize(prof, budget):
    tb = {s['id']: general_strength(s, max(budget, 4)) * 1e-3 for s in SHEETS}
    score = lambda sel: expected(sel, prof, budget) + sum(tb[s['id']] for s in sel)
    # greedy start by individual best-option value
    ranked = sorted(SHEETS, key=lambda s: (max(options(s, prof, budget) or [0]), tb[s['id']]), reverse=True)
    sel = ranked[:10]
    best = score(sel)
    improved = True
    while improved:
        improved = False
        for i in range(10):
            for cand in SHEETS:
                if cand in sel:
                    continue
                trial = sel[:i] + [cand] + sel[i + 1:]
                sc = score(trial)
                if sc > best + 1e-9:
                    sel, best, improved = trial, sc, True
    sel.sort(key=lambda s: (max(options(s, prof, budget) or [0]), tb[s['id']]), reverse=True)
    return sel, expected(sel, prof, budget)
