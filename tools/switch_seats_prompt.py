"""Show a button icon in the "switch seats" vehicle prompts (Classic Controller).

usage: python tools/switch_seats_prompt.py <DATA folder> [--revert]

The prompts "[switchSeats] Switch Position", "... Bombing Camera", "... Pilot Seat",
"... Cycle Turret" and "There is no driver, Press [switchSeats] to switch seats"
(strings_wi_v12/english/strings_global.bs) never get
an icon, with the Wiimote or the Classic Controller: the Wii rules bind switchSeats to the input
"two", and the prompt tag resolver finds no icon for "two" (a tag on another action bound to "two",
[miscMenu], gets none either; tested in Dolphin).

The tag is replaced by [minus], which resolves. With a Classic Controller in a vehicle, the icon
table (tools/glyphs.py) draws b for it, the button that switches seats there ('-' shows the
scores). Each string is rewritten in place (same start, shorter text, NUL padding), so the file
keeps its size and offsets. Known limit: with the Wiimote these prompts show '-' (the button is 2).
"""
import hashlib
import os
import sys

REL = os.path.join('files', 'assets', 'bf', 'strings_wi_v12', 'english', 'strings_global.bs')
OLD_TAG, NEW_TAG = b'[switchSeats]', b'[minus]'
STRINGS = [b'There is no driver, Press [switchSeats] to switch seats', b'[switchSeats] Switch Position',
           b'[switchSeats] Bombing Camera', b'[switchSeats] Pilot Seat', b'[switchSeats] Cycle Turret']
ORIG_MD5 = '3dbf69dd060343c8c0a04bf012ae93dd'


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    path = os.path.join(sys.argv[1], REL)
    revert = '--revert' in sys.argv[2:]
    data = bytearray(open(path, 'rb').read())
    done = 0
    for old in STRINGS:
        new = old.replace(OLD_TAG, NEW_TAG)
        src, dst = (new, old) if revert else (old, new)
        i = data.find(b'\0' + src + b'\0')
        if i < 0:
            if data.find(b'\0' + dst + b'\0') >= 0:
                continue                      # already done
            sys.exit('not found: %s' % src.decode())
        assert data.find(b'\0' + src + b'\0', i + 1) < 0, 'twice: %s' % src.decode()
        i += 1
        if revert:   # the slot of the longer text was padded with NULs
            assert data[i + len(new):i + len(old)] == bytes(len(old) - len(new)), old
        data[i:i + len(old)] = dst + bytes(len(old) - len(dst))
        done += 1
    open(path, 'wb').write(data)
    md5 = hashlib.md5(data).hexdigest()
    print('%s: %d prompt(s) %s, MD5 %s%s' % (path, done, 'restored' if revert else 'patched', md5,
                                           ' (original)' if md5 == ORIG_MD5 else ''))


if __name__ == '__main__':
    main()
