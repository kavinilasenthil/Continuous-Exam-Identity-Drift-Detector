import pandas as pd

COLUMNS = ['key', 'keydown_time', 'keyup_time', 'dwell_time', 'flight_time']


def events_to_keystroke_csv(events, out_path):
    """Turn browser key events ({'key', 'event_type', 'timestamp'}, in ms) into a CSV."""
    downs, rows = {}, []
    for e in events:
        key = e['key'].lower()  # so 'A' and 'a' still pair up if Shift is released first
        if e['event_type'] == 'keydown':
            downs.setdefault(key, e['timestamp'])  # ignore auto-repeat while held
        elif e['event_type'] == 'keyup' and key in downs:
            down = downs.pop(key)
            rows.append({'key': e['key'], 'keydown_time': down,
                         'keyup_time': e['timestamp'],
                         'dwell_time': e['timestamp'] - down})

    df = pd.DataFrame(rows, columns=COLUMNS)  # works even with no key presses
    df = df.sort_values('keydown_time').reset_index(drop=True)
    df['flight_time'] = df['keydown_time'].shift(-1) - df['keyup_time']  # gap to next key
    df.to_csv(out_path, index=False)
    return out_path
