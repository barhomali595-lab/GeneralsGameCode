#!/usr/bin/env python3
# apply16.py - patches GeneralsGameCode (Zero Hour) for 16 players. Run from the repo root.
import re, sys, os

def rd(p):
    t = open(p, 'rb').read().decode('latin-1')
    crlf = '\r\n' in t
    return t.replace('\r\n', '\n'), crlf

def wr(p, t, crlf):
    if crlf: t = t.replace('\n', '\r\n')
    open(p, 'wb').write(t.encode('latin-1'))
    print('patched', p)

def sub(p, pairs):
    t, crlf = rd(p)
    for old, new in pairs:
        if t.count(old) != 1:
            sys.exit('ERROR %s: expected 1 match, got %d for: %r' % (p, t.count(old), old[:70]))
        t = t.replace(old, new)
    wr(p, t, crlf)

def after(p, anchor_re, add):
    t, crlf = rd(p)
    ms = list(re.finditer(anchor_re, t))
    if len(ms) != 1:
        sys.exit('ERROR %s: anchor matched %d times: %s' % (p, len(ms), anchor_re))
    e = ms[0].end()
    wr(p, t[:e] + add + t[e:], crlf)

MD = 'GeneralsMD/Code/GameEngine/'
MENUS = MD + 'Source/GameClient/GUI/GUICallbacks/Menus/'

# 1) NetworkDefs.h : 16 slots
sub('Core/GameEngine/Include/GameNetwork/NetworkDefs.h',
    [("MAX_PLAYER = 7,", "MAX_PLAYER = 15,")])

# 2) GameCommon.h : more players, 32-bit mask
sub('Core/GameEngine/Include/Common/GameCommon.h', [
    ("MAX_PLAYER_COUNT = 16", "MAX_PLAYER_COUNT = 24"),
    ("\tconst PlayerMaskType PLAYERMASK_NONE = 0x0;\n#else",
     "\tconst PlayerMaskType PLAYERMASK_NONE = 0x0;\n#elif MAX_PLAYER_COUNT <= 32\n\ttypedef UnsignedInt PlayerMaskType;\n\tconst PlayerMaskType PLAYERMASK_ALL = 0xffffffff;\n\tconst PlayerMaskType PLAYERMASK_NONE = 0x0;\n#else"),
])
# keep the comment on MAX_PLAYER_COUNT harmless; nothing else changes there

# 3) WellKnownKeys.h (both games)
for p in [MD + 'Include/Common/WellKnownKeys.h', 'Generals/Code/GameEngine/Include/Common/WellKnownKeys.h']:
    after(p, r'DEFINE_KEY\(Player_8_Start\)',
          ''.join('\nDEFINE_KEY(Player_%d_Start)' % n for n in range(9, 17)))

# 4) INIMapCache.cpp
after('Core/GameEngine/Source/Common/INI/INIMapCache.cpp',
      r'\t\{ "Player_8_Start".*?\},\n',
      ''.join('\t{ "Player_%d_Start",\t\t\t\t\tINI::parseCoord3D,\tnullptr,\toffsetof( MapMetaDataReader, m_waypoints ) + sizeof(Coord3D) * %d },\n' % (n, n - 1) for n in range(9, 17)))

# 5) WorldBuilder waypoint combo
for p in ['GeneralsMD/Code/Tools/WorldBuilder/src/WaypointOptions.cpp', 'Generals/Code/Tools/WorldBuilder/src/WaypointOptions.cpp']:
    after(p, r'\t\tpCombo->AddString\(\(TheNameKeyGenerator->keyToName\(TheKey_Player_8_Start\)\)\.str\(\)\);\n',
          ''.join('\t\tpCombo->AddString((TheNameKeyGenerator->keyToName(TheKey_Player_%d_Start)).str());\n' % n for n in range(9, 17)))

# 6) Skirmish options menu null guards
sub(MENUS + 'SkirmishGameOptionsMenu.cpp', [
    ("\t\tif(buttonMapStartPositions[i] == win)\n\t\t\tbreak;\n\t\tICoord2D tempPos;",
     "\t\tif(buttonMapStartPositions[i] == win)\n\t\t\tbreak;\n\t\tif(buttonMapStartPositions[i] == nullptr)\n\t\t\tcontinue; // 16-player patch: some layouts have fewer than MAX_SLOTS buttons\n\t\tICoord2D tempPos;"),
    ("\t\t\t\tGadgetButtonSetText(buttonMapStartPositions[gs->getApparentStartPos()], TheGameText->fetch(displayNumber));",
     "\t\t\t\tif (buttonMapStartPositions[gs->getApparentStartPos()])\n\t\t\t\t\tGadgetButtonSetText(buttonMapStartPositions[gs->getApparentStartPos()], TheGameText->fetch(displayNumber));"),
    ("\t\t\t\tGadgetButtonSetText(buttonMapStartPositions[gs->getStartPos()], TheGameText->fetch(displayNumber));",
     "\t\t\t\tif (buttonMapStartPositions[gs->getStartPos()])\n\t\t\t\t{\n\t\t\t\tGadgetButtonSetText(buttonMapStartPositions[gs->getStartPos()], TheGameText->fetch(displayNumber));"),
    ("\t\t\t\tbuttonMapStartPositions[gs->getStartPos()]->winSetTooltip(temp);\n",
     "\t\t\t\tbuttonMapStartPositions[gs->getStartPos()]->winSetTooltip(temp);\n\t\t\t\t}\n"),
])

# 7) Map select menus null guards
for f in ['SkirmishMapSelectMenu.cpp', 'LanMapSelectMenu.cpp', 'WOLMapSelectMenu.cpp']:
    sub(MENUS + f, [(
        "\t\tbuttonMapStartPosition[i]->winHide(TRUE);\n\t\tbuttonMapStartPosition[i]->winEnable(FALSE);\n",
        "\t\tif (buttonMapStartPosition[i])\n\t\t{\n\t\t\tbuttonMapStartPosition[i]->winHide(TRUE);\n\t\t\tbuttonMapStartPosition[i]->winEnable(FALSE);\n\t\t}\n")])

# 8) LoadScreen (MultiPlayerLoadScreen only)
p = 'Core/GameEngine/Source/GameClient/GUI/LoadScreen.cpp'
t, crlf = rd(p)
a = t.index('void MultiPlayerLoadScreen::init( GameInfo *game )')
b = t.index('void MultiPlayerLoadScreen::reset()')
seg = t[a:b]
def rep(old, new):
    global seg
    if seg.count(old) != 1: sys.exit('ERROR LoadScreen: %r' % old[:60])
    seg = seg.replace(old, new)
rep("\t\t// set the progressbar to zero\n\t\tGadgetProgressBarSetProgress(m_progressBars[i], 0 );\n",
    "\t\t// set the progressbar to zero\n\t\t// 16-player patch: the load screen layout only has windows for 8 players\n\t\tif (m_progressBars[i])\n\t\t\tGadgetProgressBarSetProgress(m_progressBars[i], 0 );\n")
rep("\t\tColor houseColor = TheMultiplayerSettings->getColor(slot->getApparentColor())->getColor();\n",
    "\t\t// 16-player patch: more players than load screen rows -> just keep the lookup, skip drawing\n\t\tif (!m_progressBars[netSlot] || !m_playerNames[netSlot] || !m_playerSide[netSlot])\n\t\t{\n\t\t\tm_playerLookup[i] = netSlot;\n\t\t\tnetSlot++;\n\t\t\tcontinue;\n\t\t}\n\n\t\tColor houseColor = TheMultiplayerSettings->getColor(slot->getApparentColor())->getColor();\n")
rep("\tfor(i = netSlot; i < MAX_SLOTS; ++i)\n\t{\n\t\tm_progressBars[i]->winHide(TRUE);\n\t\tm_playerNames[i]->winHide(TRUE);\n\t\tm_playerSide[i]->winHide(TRUE);\n\t\tteamWin[i]->winHide(TRUE);\n\t}\n",
    "\tfor(i = netSlot; i < MAX_SLOTS; ++i)\n\t{\n\t\tif (m_progressBars[i])\n\t\t\tm_progressBars[i]->winHide(TRUE);\n\t\tif (m_playerNames[i])\n\t\t\tm_playerNames[i]->winHide(TRUE);\n\t\tif (m_playerSide[i])\n\t\t\tm_playerSide[i]->winHide(TRUE);\n\t\tif (teamWin[i])\n\t\t\tteamWin[i]->winHide(TRUE);\n\t}\n")
wr(p, t[:a] + seg + t[b:], crlf)

# 9) ScoreScreen: only 8 rows exist
p = MENUS + 'ScoreScreen.cpp'
t, crlf = rd(p)
proto = "void hideWindows( Int pos );"
if t.count(proto) != 1: sys.exit('ERROR ScoreScreen proto')
t = t.replace(proto, "// 16-player patch: the score screen layout only has 8 player rows\nstatic const Int SCORESCREEN_ROWS = 8;\n" + proto)
def fix(sig, old, new):
    global t
    a = t.index(sig + '\n{')
    i = t.index(old, a)
    if i - a > 400: sys.exit('ERROR ScoreScreen ' + sig)
    t = t[:i] + new + t[i + len(old):]
fix("void populatePlayerInfo( Player *player, Int pos)", "pos >= MAX_SLOTS", "pos >= SCORESCREEN_ROWS")
fix("void hideWindows( Int pos )", "pos >= MAX_SLOTS", "pos >= SCORESCREEN_ROWS")
fix("void hideWindows( Int pos )", "for( Int i = pos; i < MAX_SLOTS; ++i)", "for( Int i = pos; i < SCORESCREEN_ROWS; ++i)")
fix("void setObserverWindows( Player *player, Int i )", "i >= MAX_SLOTS", "i >= SCORESCREEN_ROWS")
wr(p, t, crlf)

print('ALL PATCHES APPLIED')
