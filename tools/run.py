import itertools, json, sys
import os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from model import *

BANKS = [0, 2, 4, 6]  # extra tickets saved from other sources in the deck

# ---------------------------------------------------------------------------
# Name-sticker value functions
# ---------------------------------------------------------------------------
vowels = lambda n: uniq_vowels(n)
count_o = lambda n: letters(n).count('o')
count_u = lambda n: letters(n).count('u')
len8 = lambda n: 1.0 if len(letters(n)) >= 8 else 0.0
len7 = lambda n: 1.0 if len(letters(n)) <= 7 else 0.0
words = lambda n: len(n.split(' '))
initial = lambda n: INITIAL_FREQ.get(n[0].upper(), 0)

def rocketship(hand):
    names = [n for s in hand for n in s['names']]
    best = 0
    for L in set(n[0].upper() for n in names):
        best = max(best, min(2, sum(1 for n in names if n[0].upper() == L)))
    # tie-break toward the guide's plan: ten sheets with a C sticker guarantee two C's
    return best + (0.01 if sum(1 for n in names if n[0].upper() == 'C') >= 2 else 0)

def animate_object(bank):
    budget = 7 + bank
    def fn(hand):
        best = 0
        pts = [p for s in hand for p in s['pts']]
        abs_ = [a for s in hand for a in s['abilities']]
        for p in pts:
            if p['cost'] > budget:
                continue
            base = p['p'] * 0.8 + p['t'] * 0.4  # token starts with no P/T at all
            rest = budget - p['cost']
            extra = max([a['score'] for a in abs_ if a['cost'] <= rest] or [0])
            best = max(best, base + extra)
        return best
    return fn

LTB = ('leaves the battlefield', 'dies', 'Whenever this creature attacks', 'Haste')

def scampire_bonus():
    return None

# ---------------------------------------------------------------------------
# Card profiles
# role: placer | name | art | payoff | tickets
# ---------------------------------------------------------------------------
ALL = {'ability', 'pt'}
C = []
def card(name, cid, legal, role, how, grant=0, guide='', **prof):
    C.append(dict(name=name, ci=cid, legal=legal, role=role, how=how, grant=grant, guide=guide, prof=prof))

# Placers that can use any sticker
card('Aerialephant', 'W', True, 'placer', 'ETB: 1 ticket, then any sticker on a nonland permanent you own', 1, kinds=ALL)
card('Ambassador Blorpityblorpboop', 'GU', True, 'placer', 'ETB: 3 tickets + any sticker. Its base P/T becomes the total P/T of all your stickers, so big P/T stickers count double.', 3,
     kinds=ALL, pt_fn=lambda p, t: (p + t) * 0.55)
card('Animate Object', 'U', False, 'placer', '7 tickets; your object becomes a creature token with the P/T sticker you place, plus an ability sticker if you have tickets left. The listed pick is the P/T sticker.', 7, kinds=ALL, special='animate')
card('Bioluminary', 'U', True, 'placer', 'Repeatable: 2 tickets + any sticker on each combat-damage hit', 2, kinds=ALL, k=2)
card('Carnival Carnivore', 'B', True, 'placer', 'ETB: 1 ticket + any sticker', 1, kinds=ALL)
card('Chicken Troupe', 'G', True, 'placer', 'ETB: 1 ticket + any sticker', 1, kinds=ALL)
card('Clandestine Chameleon', 'G', True, 'placer', 'ETB: 2 tickets + any sticker; it also gains every ability sticker you own, so ability stickers are worth more', 2, kinds=ALL, ability_mult=1.4)
card('Command Performance', 'U', True, 'placer', 'Modes: 2 tickets + any sticker', 2, kinds=ALL)
card('Costume Shop', '', True, 'placer', 'Attraction: repeatable sticker, no tickets of its own', 0, kinds=ALL, k=2)
card('Cover the Spot', '', False, 'placer', 'Attraction prize: 4 tickets + any sticker', 4, kinds=ALL)
card('Done for the Day', 'G', True, 'placer', 'End step: 1 ticket each turn; a sticker if you control an Employee, Performer and Robot', 2, kinds=ALL)
card('Finishing Move', 'G', True, 'placer', '2 tickets + any sticker', 2, kinds=ALL)
card('Gift Shop', '', False, 'placer', 'Attraction: 3 tickets on one visit, any sticker on another', 3, kinds=ALL)
card('Glitterflitter', 'U', True, 'placer', 'ETB: 1 ticket + any sticker', 1, kinds=ALL)
card('Lineprancers', 'G', True, 'placer', 'ETB: 2 tickets + a power/toughness sticker on a creature', 2, kinds={'pt'})
card('Minotaur de Force', 'R', True, 'placer', 'ETB: 1 ticket + any sticker', 1, kinds=ALL)
card('Park Bleater', 'W', True, 'placer', 'A ticket per creature you own entering; repeatable sticker on a creature that entered this turn', 3, kinds=ALL, k=2)
card('Pin Collection', 'W', True, 'placer', 'Free ability sticker with ticket cost <= X; both the Equipment and the equipped creature have it, so triggers and tap abilities double up. Saved tickets here = extra X mana.', 0, kinds={'ability'}, special='pin',
     guide='Doubles: exalted x2 (Cannonball), Magecraft (Homunculus), 2 damage per ETB (Geek Lotus), drain (Flamingo); taps twice and is never summoning sick: mana (Squirrel, Pants, Dinosaur), untap (Acrobat Toast); sac/exile outlets (Elephant Meteor, Flamingo); hexproof (Trapeze Elf).')
card('Prize Wall', 'U', True, 'placer', 'Repeatable: U,T for a ticket; 4U,T for any sticker', 2, kinds=ALL, k=2)
card('Robo-Piñata', 'W', True, 'placer', 'Dies: 2 tickets OR a sticker (so the sticker uses banked tickets)', 0, kinds=ALL)
card('Scampire', 'B', True, 'placer', 'ETB: 1 ticket + sticker on a creature card in your graveyard; reanimates it each turn, so leave/die/attack stickers retrigger', 1, kinds=ALL, special='scampire')
card('Stiltstrider', 'G', True, 'placer', 'ETB: 2 tickets + any sticker', 2, kinds=ALL)
card('Ticketomaton', '', True, 'placer', 'ETB: 1 ticket + any sticker', 1, kinds=ALL)
card('Tusk and Whiskers', 'GW', True, 'placer', 'Repeatable ticket + sticker; ability stickers on creatures also add a +1/+1 counter', 1, kinds=ALL, k=2, ability_bonus=1.5)
card('Wicker Picker', '', True, 'placer', 'Gives creature spells sticker kicker {1}: many stickers per game, no tickets of its own', 0, kinds=ALL, k=2)
card('Wicker Picker (counters deck)', '', True, 'placer', 'Wicker Picker in a counters deck (Hallar, Verazol, Atraxa): tickets are counters you can proliferate, and counter-themed stickers get a bonus', 0, kinds=ALL, k=2, special='counters',
     guide='Twelve counter-relevant sheets: Brushwagg (persist), Elephant Meteor (proliferate), Dead Squirrel (infect), Juggler (bolster), Coward Parade (mentor), Bamboozle (tickets, undying), Seltzer (monstrosity), Tourist Laser (outlast, 7 tickets), Elder Kitty, Ogre Bupkis, Angel Flame (heroic), Lightning Mage (landfall).')
card('Scavenger Hunt', '', False, 'placer', 'Attraction prize (all 6 versions): 2 tickets + any sticker', 2, kinds=ALL)
card('Trivia Contest', '', False, 'placer', 'Attraction prize (all 6 versions): 3 tickets + any sticker', 3, kinds=ALL)

# Name-sticker cards
card('_____ Balls of Fire', 'R', True, 'name', 'Damage = number of o\'s in all its name stickers, and it re-triggers whenever you add another, so you want several o-heavy stickers per draw', name_fn=count_o, kinds={'name'}, k=3,
     guide='Guide pick: the ten sheets with a 2+ o sticker (Contortionist, Loxodon, Notorious have three).')
card('_____ Bird Gets the Worm', 'W', True, 'name', 'Gain life = unique vowels on the name sticker', name_fn=vowels, kinds={'name'})
card('_____ Goblin', 'R', True, 'name', 'Add R for each unique vowel on the name sticker (Y counts)', name_fn=vowels, kinds={'name'},
     guide='The standout sticker card for Commander: with the nine 4+ vowel sheets it always nets mana. Delusionary has all six vowels for six red. Pairs with Cloudstone Curio-style bounce loops.')
card('_____-o-saurus', 'G', True, 'name', '+1/+1 counter per unique vowel on the name sticker', name_fn=vowels, kinds={'name'})
card('Wizards of the _____', 'U', True, 'name', 'Look at X cards, X = unique vowels on the name sticker', name_fn=vowels, kinds={'name'})
card('Wolf in _____ Clothing', 'B', True, 'name', 'Up to X creatures get -1/-1, X = unique vowels', name_fn=vowels, kinds={'name'})
card('Make a _____ Splash', 'U', True, 'name', 'Tap X creatures, X = number of u\'s in its name stickers; re-triggers on each new sticker', name_fn=count_u, kinds={'name'}, k=3,
     guide='Only four sheets have a word with 2+ u\'s: Homunculus, Fungus, Unassuming, Unglued.')
card('Fight the _____ Fight', 'G', True, 'name', '+0/+2 if the name sticker has 8+ letters', name_fn=len8, kinds={'name'})
card('Last Voyage of the _____', 'B', True, 'name', '+2/+0 if the name sticker has 7 or fewer letters', name_fn=len7, kinds={'name'})
card('_____ _____ Rocketship', '', True, 'name', 'Two name stickers; +1/+1 per sticker starting with the letter you choose, so you want two sharing a first letter', special='rocket', kinds={'name'},
     guide='Ten sheets have a C sticker, so a C-heavy set guarantees +2/+2.')
card('Knight in _____ Armor', 'W', False, 'name', 'Protection from names starting with the sticker\'s first letter, so common initials (S, C, T, G, B) are best', name_fn=initial, kinds={'name'})
card('Angelic Harold', 'UW', False, 'name', 'Creatures with 3+ words in their name get +1/+1; two-word stickers add more words', name_fn=words, kinds={'name'})
for n, ci, how in [('Baaallerina', 'U', 'Any name sticker works'), ('Sword-Swallowing Seraph', 'W', 'Any name sticker works'),
                   ('_____ _____ _____ Trespasser', 'U', 'Any name sticker works'), ('A Good Day to Pie', 'W', 'Triggers on any name sticker on a creature')]:
    card(n, ci, True, 'name', how + ' - every sheet has three, so the sheet choice is about your other sticker cards', kinds={'name'}, name_fn=lambda n: 1.0)

# Art-sticker cards: art stickers have no rules text, so sheets tie
for n, ci, legal in [('Proficient Pyrodancer', 'R', True), ('Roxi, Publicist to the Stars', 'RU', True), ('Unlawful Entry', 'U', True),
                     ('Art Appreciation', 'R', False), ('Astroquarium', 'U', False), ('Focused Funambulist', 'U', False),
                     ('Juggletron', 'R', False), ('Haberthrasher', 'B', False)]:
    card(n, ci, legal, 'art', 'Uses art stickers only. Every sheet has three, so pick sheets for the rest of your sticker cards.', kinds={'art'})

# Payoffs / ticket sources with no sticker placement of their own
for n, ci, legal, how in [
    ('Big Winner', 'R', True, 'Wants any stickered permanent (a free name sticker does it)'),
    ('Croakid Amphibonaut', 'U', True, 'Wants any stickered permanent'),
    ('Grabby Tabby', 'G', True, 'Wants any stickered permanent'),
    ('Sanguine Sipper', 'W', True, 'Wants any stickered permanent'),
    ('Scared Stiff', 'B', True, 'Wants any stickered permanent'),
    ('Goblin Airbrusher', 'R', True, 'Treasure whenever you place a sticker'),
    ('Wee Champion', 'R', True, 'Grows whenever you place a sticker'),
    ('Solaflora, Intergalactic Icon', 'W', False, 'Stickers on it apply to all your creatures'),
    ('Tchotchke Elemental', 'G', False, 'Grows whenever you place a sticker'),
    ('Blorbian Buddy', 'G', True, 'Ticket source'),
    ('Ticket Turbotubes', '', True, 'Ticket source')]:
    card(n, ci, legal, 'payoff', how + '. Places no stickers itself, so use the deck-wide set.', kinds=ALL)

# ---------------------------------------------------------------------------
def build_profile(c, bank):
    prof = dict(c['prof'])
    budget = min(6, c['grant'] + bank)
    sp = prof.get('special')
    if sp == 'animate':
        prof['pair_fn'] = animate_object(bank)
    elif sp == 'rocket':
        prof['pair_fn'] = rocketship
    elif sp == 'pin':
        prof['free_limit'] = min(6, 2 + bank)  # X=2 on curve (3 mana), more X with more mana
        budget = prof['free_limit']
    if c['role'] in ('art', 'payoff'):
        prof = dict(GENERAL)
        budget = min(6, 2 + bank)
    return prof, budget

def scampire_adjust(sheets):
    out = []
    for s in sheets:
        s2 = dict(s); s2['abilities'] = []
        for a in s['abilities']:
            a2 = dict(a)
            t = a['text']
            if 'leaves the battlefield' in t or 'dies' in t:
                a2['score'] = min(10, a['score'] + 3)
            if a['text'] == 'Haste':
                a2['score'] = 1
            s2['abilities'].append(a2)
        out.append(s2)
    return out

PIN_DOUBLE = {(4,0),(26,1),(32,1),(46,1),(8,0),(38,0),(45,0),(19,1),(7,0),(46,0),(5,1)}
COUNTERS = {(3,1),(7,1),(8,1),(13,0),(17,0),(18,0),(18,1),(20,1),(21,0),(21,1),(33,1),(40,0),(42,0),(48,0)}
def boost(sheets, keys, mult=1.0, add=0.0):
    out = []
    for s in sheets:
        s2 = dict(s); s2['abilities'] = []
        for i, a in enumerate(s['abilities']):
            a2 = dict(a)
            if (s['id'], i) in keys:
                a2['score'] = min(10, a['score'] * mult + add)
            s2['abilities'].append(a2)
        out.append(s2)
    return out

def optimize_fast(prof, budget, sheets):
    idx = {s['id']: i for i, s in enumerate(sheets)}
    opts = [sorted(options(s, prof, budget), reverse=True) if not prof.get('pair_fn') else None for s in sheets]
    k = prof.get('k', 1)
    tri = {}
    for a, b, c in itertools.combinations(range(48), 3):
        if prof.get('pair_fn'):
            v = prof['pair_fn']((sheets[a], sheets[b], sheets[c]))
        else:
            v = sum(sorted(opts[a][:k] + opts[b][:k] + opts[c][:k], reverse=True)[:k])
        tri[(a, b, c)] = v
    tb = [general_strength(s, max(budget, 4)) * 1e-3 for s in sheets]
    def exp(sel):
        ss = sorted(sel)
        return sum(tri[t] for t in itertools.combinations(ss, 3)) / 120
    solo = [(opts[i][0] if opts[i] else 0) if opts[i] is not None else 0 for i in range(48)]
    start = sorted(range(48), key=lambda i: (solo[i], tb[i]), reverse=True)[:10]
    score = lambda sel: exp(sel) + sum(tb[i] for i in sel)
    def climb(sel):
        best = score(sel)
        improved = True
        while improved:
            improved = False
            for pos in range(10):
                for cand in range(48):
                    if cand in sel:
                        continue
                    trial = sel[:pos] + [cand] + sel[pos + 1:]
                    sc = score(trial)
                    if sc > best + 1e-9:
                        sel, best, improved = trial, sc, True
        return sel, best
    sel, best = climb(start)
    if prof.get('pair_fn'):  # bumpier objective: add random restarts
        import random
        rng = random.Random(7)
        seeds = [rng.sample(range(48), 10) for _ in range(12)]
        for L in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':  # letter-themed seeds (Rocketship)
            withL = sorted([i for i in range(48) if any(n[0].upper() == L for n in sheets[i]['names'])], key=lambda i: -tb[i])
            if len(withL) >= 10: seeds.append(withL[:10])
        for sd in seeds:
            s2, b2 = climb(sd)
            if b2 > best + 1e-9:
                sel, best = s2, b2
    # order by how much each sheet contributes (drop-one loss), then general strength
    e = exp(sel)
    def contrib(i):
        rest = [j for j in sel if j != i]
        # value of the sheet = avg hand value of hands containing it
        hs = [tri[tuple(sorted(t))] for t in itertools.combinations(frozen, 3) if i in t]
        return sum(hs) / len(hs)
    frozen = list(sel)
    sel.sort(key=lambda i: (contrib(i), tb[i]), reverse=True)
    # flex slot: swapping it for the card's weakest sheet costs nothing for this card
    worst = min((i for i in range(48) if i not in sel), key=lambda i: (solo[i], tb[i]))
    flex = set(i for i in sel if exp([worst if j == i else j for j in sel]) >= e - 1e-9)
    global LAST_FLEX
    LAST_FLEX = set(sheets[i]['id'] for i in flex)
    # how many sheets would score the same as the 10th (ties) -> flag flexible picks
    return [sheets[i]['id'] for i in sel], e

def best_pick(prof, budget, sheet):
    """Describe the sticker this card would usually take from a sheet."""
    best, label = None, ''
    for a in sheet['abilities']:
        lim = prof.get('free_limit')
        ok = (a['cost'] <= lim) if lim is not None else (a['cost'] <= budget)
        if 'ability' in prof['kinds'] and ok:
            v = a['score'] * prof.get('ability_mult', 1) + prof.get('ability_bonus', 0) - (0 if lim is not None else TICKET_TAX * a['cost'])
            if best is None or v > best:
                best, label = v, ('a', a['cost'], a['text'])
    if 'pt' in prof['kinds']:
        for p in sheet['pts']:
            if p['cost'] <= budget:
                v = prof.get('pt_fn', pt_value_generic)(p['p'], p['t']) - TICKET_TAX * p['cost']
                if best is None or v > best:
                    best, label = v, ('p', p['cost'], f"{p['p']}/{p['t']}")
    if 'name' in prof['kinds'] and prof.get('name_fn'):
        for n in sheet['names']:
            v = prof['name_fn'](n)
            if best is None or v > best:
                best, label = v, ('n', 0, n)
    return label

def best_ref(prof, budget, sheet):
    """(ref, value) of the best sticker on a sheet for this card; ref like a0/a1/p0/p1/n0..n2."""
    best, ref = None, None
    lim = prof.get('free_limit')
    if 'ability' in prof['kinds']:
        for i, a in enumerate(sheet['abilities']):
            ok = (a['cost'] <= lim) if lim is not None else (a['cost'] <= budget)
            if ok:
                v = a['score'] * prof.get('ability_mult', 1) + prof.get('ability_bonus', 0) - (0 if lim is not None else TICKET_TAX * a['cost'])
                if best is None or v > best: best, ref = v, f'a{i}'
    if 'pt' in prof['kinds']:
        for i, p in enumerate(sheet['pts']):
            if p['cost'] <= budget:
                v = prof.get('pt_fn', pt_value_generic)(p['p'], p['t']) - TICKET_TAX * p['cost']
                if best is None or v > best: best, ref = v, f'p{i}'
    if 'name' in prof['kinds'] and prof.get('name_fn'):
        for i, n in enumerate(sheet['names']):
            v = prof['name_fn'](n)
            if best is None or v > best: best, ref = v, f'n{i}'
    return ref, (round(best, 2) if best is not None else None)

UNITS = {}
results = []
cache = {}
for c in C:
    entry = {k: c[k] for k in ('name', 'ci', 'legal', 'role', 'how', 'grant', 'guide')}
    fn = c['prof'].get('name_fn')
    entry['unit'] = {vowels: 'unique vowels on your best name sticker', count_o: "o's across your three best name stickers",
                     count_u: "u's across your three best name stickers", len8: 'chance a sticker has 8+ letters', len7: 'chance a sticker has 7 or fewer letters',
                     words: 'words on your best name sticker'}.get(fn, '') if fn else ''
    if c['prof'].get('special') == 'rocket': entry['unit'] = 'matching first letters (2 = +2/+2 guaranteed)'
    entry['metric'] = {vowels: 'vowels', count_o: 'o', count_u: 'u', len8: 'len8', len7: 'len7', words: 'words', initial: 'initial'}.get(fn, 'any' if fn else '') if fn else ''
    sp_ = c['prof'].get('special')
    if sp_ == 'rocket': entry['metric'] = 'rocket'
    elif sp_ == 'animate': entry['metric'] = 'animate'
    elif c['name'].startswith('Ambassador'): entry['metric'] = 'ptsum'
    elif c['name'] == 'Lineprancers': entry['metric'] = 'ptonly'
    elif sp_ == 'pin': entry['metric'] = 'pin'
    
    entry['banks'] = {}
    for bank in BANKS:
        prof, budget = build_profile(c, bank)
        sp = prof.get('special')
        sheets = scampire_adjust(SHEETS) if sp == 'scampire' else boost(SHEETS, PIN_DOUBLE, 1.6) if sp == 'pin' else boost(SHEETS, COUNTERS, add=3) if sp == 'counters' else SHEETS
        key = None if prof.get('pair_fn') or prof.get('special') or prof.get('name_fn') or prof.get('pt_fn') or prof.get('ability_mult') or prof.get('ability_bonus') \
            else (tuple(sorted(prof['kinds'])), prof.get('k', 1), budget)
        if key and key in cache:
            ids, e = cache[key]
        else:
            ids, e = optimize_fast(prof, budget, sheets)
            if key:
                cache[key] = (ids, e)
        byid = {s['id']: s for s in sheets}
        flexset = cache.get(('flex',) + (key or (c['name'], bank)), None)
        if flexset is None:
            flexset = LAST_FLEX
            cache[('flex',) + (key or (c['name'], bank))] = flexset
        picks = []
        for i in ids:
            if i in flexset and c['role'] not in ('art', 'payoff'):
                fb = budget if (budget >= 2 and c['role'] == 'placer') else min(6, 2 + bank)
                lab = best_pick(GENERAL, fb, SHEETS[[s['id'] for s in SHEETS].index(i)])
                picks.append({'id': i, 'pick': lab, 'flex': True})
                continue
            if sp == 'animate':
                ap = dict(kinds={'pt'}, pt_fn=lambda p, t: p * 0.8 + t * 0.4)
                lab = best_pick(ap, budget, byid[i])
            elif sp == 'rocket':
                cn = [n for n in byid[i]['names'] if n[0].upper() == 'C']
                lab = ('n', 0, cn[0] if cn else byid[i]['names'][0])
            else:
                lab = best_pick(prof, budget, byid[i])
            picks.append({'id': i, 'pick': lab})
        picks.sort(key=lambda p: bool(p.get('flex')))  # flex slots last (stable)
        allmap = None
        if sp == 'animate':
            allmap = {s['id']: best_ref(dict(kinds={'pt'}, pt_fn=lambda p, t: p * 0.8 + t * 0.4), budget, s) for s in sheets}
        elif not prof.get('pair_fn'):
            allmap = {s['id']: best_ref(prof, budget, s) for s in sheets}
        # For the deck builder: each sheet's top-k option values for this card (k>1 only; k=1 uses 'all')
        kk = prof.get('k', 1)
        tops = None
        if kk > 1 and not prof.get('pair_fn'):
            tops = {s['id']: [round(v, 3) for v in sorted(options(s, prof, budget), reverse=True)[:kk]] for s in sheets}
        entry['banks'][bank] = {'budget': budget, 'ev': round(e, 2), 'picks': picks, 'all': allmap, 'k': kk, 'tops': tops,
                                'special': sp if sp in ('animate', 'rocket') else None}
    results.append(entry)
    print(c['name'], [p['id'] for p in entry['banks'][2]['picks']], entry['banks'][2]['ev'], flush=True)

json.dump({'sheets': SHEETS, 'cards': results, 'banks': BANKS}, open(os.path.join(HERE, 'results.json'), 'w'), indent=1)
