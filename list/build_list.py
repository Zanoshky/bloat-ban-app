"""Builds data/packages.json for the app from UAD-ng's list (research/data/uad_lists.json) and our overrides.json.
Labels: Recommended to Safe, Advanced to Careful, Expert to Expert, Unsafe to Keep; overrides win.
Entries that overrides.json sets carry "o": 1, which the app's list refresh never changes.
Lint: a Safe entry whose own text says that removing it breaks a feature becomes Careful, with that sentence as our
reason ("x"), unless overrides.json names it in reviewed_safe (a person read the text and it is harmless).
Second lint, same rule and same reviewed_safe: a Safe entry whose package name or text is about the SIM, the modem or
calling (SIM lock, UIM, GBA, modem, AT commands, IMS, VoLTE, Wi-Fi calling, eSIM, carrier provisioning, RIL, telephony,
voicemail, caller id, call settings) becomes Careful, with our own reason. A person who taps Safe must not lose a SIM,
modem or calling function.
Guard: the list never gets looser. If a package got a looser label than the packages.json on disk, the script stops
(run it with --allow-looser after a deliberate change of the source list).
Run: python3 -I data/build_list.py (from the repo root)."""
import json, os, re, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
uad = json.load(open(os.path.join(root, 'research/data/uad_lists.json')))
ov = json.load(open(os.path.join(root, 'data/overrides.json')))
LABEL = {'Recommended': 's', 'Advanced': 'c', 'Expert': 'e', 'Unsafe': 'k'}
WHO = {'Google': 'g', 'Oem': 'o', 'Carrier': 'c', 'Aosp': 'a', 'Misc': 'm'}
ORDER = 'scek'  # mildest to strictest
out = {}
for pkg, v in uad.items():
    e = {'l': LABEL[v['removal']], 'w': WHO[v['list']], 'd': re.sub(r'REMINDER\s*:\s*', 'Note: ', v['description']).strip()}  # UAD's shouted REMINDER reads as a bug in the app
    if v.get('dependencies'): e['n'] = v['dependencies']
    if v.get('neededBy'): e['b'] = v['neededBy']
    out[pkg] = e
for pkg, (who, lab, desc) in ov['add'].items():
    out[pkg] = {'o': 1, 'l': LABEL.get({'Safe': 'Recommended', 'Careful': 'Advanced', 'Expert': 'Expert', 'Keep': 'Unsafe'}[lab]), 'w': WHO[who if who != 'Google' else 'Google'], 'd': desc}

# A package that UAD does not list is "not on the list", which the app reads as Expert. A Careful or Expert override
# must never make such a package milder, so a name that is missing here is an error. Keep may add a package.
missing = [p for kind in ('careful', 'expert') for p in ov.get(kind, {}) if p not in out]
if missing:
    sys.exit('overrides name packages that are not in the source list: ' + ', '.join(sorted(missing)))
for kind, code in (('careful', 'c'), ('expert', 'e'), ('keep', 'k')):
    for pkg, why in ov.get(kind, {}).items():
        e = out.setdefault(pkg, {'w': 'a', 'd': why, 'l': 'k'})
        # An override may raise a label, never lower it: a Keep from UAD stays Keep.
        if ORDER.index(code) > ORDER.index(e['l']): e['l'] = code
        e['x'] = why; e['o'] = 1

# The lint. A sentence says "this breaks a feature" when it has one of these phrases that no "not" or "no" holds off.
BREAKS = re.compile(
    r"\bneeded (?:for|by|to)\b|\brequired (?:for|by|to)\b|\bbreak(?:s|ing)?\b|\bstops? working\b|\bstopped working\b|"
    r"\bcrash(?:es|ed|ing)?\b|\byou(?:'ll| will) lose\b|\bwill lose\b|\bbootloop|\bboot loop|\bbrick|"
    r"\bwill not (?:be available|work)\b|\bwon't work\b|\bno longer work|\bmay not work\b|\bwill (?:disable|remove)\b|"
    r"\bnot be (?:available|able)\b|\bcauses?\b|\bcausing\b|\bdepends? on\b|\bdependency\b", re.I)
HELD_OFF = re.compile(r"(?:\bnot|n't|\bnever|\bwithout|\bnothing|\bno|\bnone)\b[^.\n]{0,25}$|\bsafe to (?:remove|delete|disable)[^.]{0,40}$|\bonly for (?:china|testing)", re.I)

def breaking_sentences(text):
    found = []
    for s in (s.strip() for s in re.split(r'(?<=[.!?])\s+|\n', text) if s.strip()):
        for m in BREAKS.finditer(s):
            if not HELD_OFF.search(s[:m.start()]):
                found.append(s); break
    return found

reviewed = set(ov.get('reviewed_safe', []))
linted = 0
for pkg, e in out.items():
    if e['l'] != 's' or e.get('o') or pkg in reviewed: continue
    hits = breaking_sentences(e['d'])
    if hits:
        e['l'] = 'c'; e['x'] = ' '.join(h[:240] for h in hits)[:480]; linted += 1

# The second lint: SIM, modem and calling parts. Words are matched whole, so "Sims 3" or "modemailer" do not count.
SIM_TEXT = re.compile(
    r"\bsim\b|\be?uicc\b|\be-?sim\b|\buim\b|\bgba\b|\bgeneric bootstrapping|modem(?!ail)|\bbaseband|\bat[- ]commands?\b|\bims\b|\bvolte\b|\bvowifi\b|"
    r"\bwi-?fi[- ]calling\b|\bcarrier provisioning\b|\boma\b|\bapn\b|\bril\b|\btelephony\b|\bimsi\b|\bvoicemail\b|\bcaller id\b|\bcall id\b|"
    r"\b(?:phone|voice|video|incoming|outgoing|spam) calls?\b|\bcall (?:log|timer|quality|forwarding|blocking|recording|settings?|redirect\w*|divert\w*|waiting|assistant|history|filter\w*|and text|protect)\b|"
    r"\bcalling (?:app|service)\b|\bu?plmn\b|\bdivert\w* your calls|\bconference call|\bin a call\b|\bqcrilhook\b|\bembms\b|\blte broadcast\b|\bradio side\b|"
    r"\bpreferred network type\b|\bnetwork (?:un)?lock\b|\bcarrier (?:switch|lock|setup|load\w*)\b|\bremote sim ?lock\b|\bemergency alerts?\b|\bservice provider code\b", re.I)
# One part of a package name, between the dots.
SIM_PART = re.compile(
    r"^(?:sim|ims\w*|uim\w*|gba\w*|atfwd\d*|volte\w*|vowifi\w*|wfc\w*|\w*esim\w*|euicc\w*|ril\w*|telephony\w*|telecom\w*|qcril\w*|\w*dialer\w*|modem(?!ail)\w*|"
    r"\w*simlock\w*|\w*simcontacts|\w*simpin|\w*virtualsim|vsimcore|softsim|vvm|\w*voicemail\w*|\w*callsetting\w*|\w*xdivert|\w*carriersetup)$", re.I)
SIM_REASON = 'Part of the SIM, the modem or calling. Removing it can stop a SIM or calling function.'

def sim_related(pkg, text):
    return bool(SIM_TEXT.search(text)) or any(SIM_PART.match(part) for part in pkg.split('.'))

simmed = []
for pkg, e in out.items():
    if e['l'] != 's' or e.get('o') or pkg in reviewed: continue
    if sim_related(pkg, e['d']):
        e['l'] = 'c'; e['x'] = SIM_REASON; simmed.append(pkg)

path = os.path.join(root, 'data/packages.json')
if os.path.exists(path) and '--allow-looser' not in sys.argv:
    old = json.load(open(path))
    looser = sorted(p for p, e in old.items() if p in out and ORDER.index(out[p]['l']) < ORDER.index(e['l']))
    dropped = sorted(p for p in old if p not in out)
    if looser or dropped:
        sys.exit('the list would get looser: %d labels milder, %d packages gone, e.g. %s' % (len(looser), len(dropped), (looser + dropped)[:5]))
json.dump(out, open(path, 'w'), separators=(',', ':'), ensure_ascii=False, sort_keys=True)
from collections import Counter
print(len(out), 'packages', dict(Counter(e['l'] for e in out.values())), os.path.getsize(path), 'bytes;', linted, 'Safe entries made Careful by the lint;', len(simmed), 'by the SIM, modem and calling lint')
if '--report' in sys.argv: print('\n'.join(sorted(simmed)))
