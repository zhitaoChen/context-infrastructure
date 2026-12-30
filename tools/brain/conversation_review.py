"""Local triage and transaction API for in-session conversation review; no model calls."""

import argparse
from collections import Counter
from datetime import datetime, timedelta
import hashlib
import json
import re
import uuid

try:
    from . import conversation_daily as daily, conversation_privacy as privacy, history, memory
except ImportError:
    import conversation_daily as daily
    import conversation_privacy as privacy
    import history
    import memory

# Explicit recurring operational prompts, not arbitrary mentions of schedules.
# Keep project-specific recurring templates out of public source; load them from
# contexts/memory/.local/triage_rules.json (Git-ignored) when configured locally.
OPERATIONAL = re.compile(
    r"^(?:继续(?:当前新todo|#\d+|todo\d+)|"
    r"每半小时持续推进|每(?:5|10|30)分钟(?:review|检查|推进)|"
    r"在当前 Pi 会话执行本仓库知识维护|每次本定时触发|继续任务#|每半小时自检)"
)
TIMER = re.compile(r"timer|定时|自检|半小时|\d+\s*(?:分钟|小时|min)", re.I)
STATE = re.compile(r"checkpoint|检查点|PID|进程|读取|先读", re.I)

# Plan B shadow signal triage: prioritize high-signal turns without skipping review.
HIGH_SIGNAL_QUERY = re.compile(
    r"不对|别这样|不应该|不要|为什么又|以后不要|改回|太啰嗦|无语|服了|搞错|没看懂|"
    r"以后默认|统一按|统一为|必须|规则|不要留|别放|禁止|不要.*替代|为什么不|怎么老是|"
    r"建议.*不要|应该先|最小化|不要暴露|不希望|应该要|复核|自动清理|永远不能|真的有删除|"
    r"适配|不融入|写一下|接通|每天都能|晚上\s*\d+\s*点|目录变成"
)
HIGH_SIGNAL_REPLY = re.compile(
    r"根因|竞态|覆写|误覆盖|校验失败|校验和|413|事故|防呆|门禁|E2E|双视口|Playwright|Fail-Closed"
)
LOW_SIGNAL_SHORT = re.compile(
    r"^(?:继续|好的|可以|可以的|行|明白|嗯|ok|yes|对|你继续|继续呀|继续啊|"
    r"弄好之后.*push|帮我.*push|你做啊|要的|好点没问题|你说的对|#\d+|C|现在咋样|跑完了吗|有没有)[。！!？?.\s]*$",
    re.I,
)


# Fingerprints of confirmed recurring prompts, without storing private template text.
RECURRING_PROMPT_DIGESTS = frozenset({
    '6593d759331eb99dd6955540bd63587d982c068ee41f640dd259d0e2c232b95e',
    '6db62398bad16e321d3c40ca9c15b2382ab023d7cfff91605ddc6b013b6c7b61',
    'ca2c02255025a76c10717b8f6b22f2449154ac7c65a7a54b28b0ae359237d6fb',
    '2fdae540f7ab638a6fff9b351557bb88371b82b1c001d10393f07e184f774121',
    '29b5b01f180268eb6571dd8f49e43bf6841e9ea9ae534a31ec584f82abe86fc1',
    'fda5a2eb038782f43648e38a084049e1632281f0b2cd879e66e2f7f325933807',
    'ecf928b38e60e918187f66d64de716188aaf5d52e2e790bbbeb97981d31b8383',
    '525df783494421e7f6788d8507c20eb000ce047a6507e50f3f50f12befd5c6eb',
    '9c4f115cd0287aac59014c7906c9bb0aadc44e65454e24bd0cca3730316b1769',
    '99dfaa9d04a5313d70b7b544d065ef2eef1f9b45ebecec152b1e77ae746671e9',
    '9b551d73515400ed1fff4c16c95d313bee1c85643a4d8d39b3c9bd9a892c5a99',
    '7db0067b31d74510327d41c8974ac3d3a96e74c4ed3b6f41ed37900ba039d685',
    'c05c85f1dd7ccf2a6b27290cca7b9eff2300909d76849e3cb5ca43c3ccc2a089',
    '00fed994f518511b9f87d72de08664f4a739c1b468d989475cad5c3db715296a',
    'b0b610f4cba6b65258b198750954ae1c419a616c21a16865692034fa3f05da33',
    'afdd6a8166f7c4513f4355814d7049ce9f222998602ceeb6710500968df85783',
    '57cb551692d81a6e46364b4317efbd0679ffcc74454cbe5c370c68e31bca1e22',
    '4436766132911864500ff0318f3e1de3e8b977543e4896d9017677255acfdd3d',
    '6a19c7577446dc14ec6f608dc28a7b2b58a19b0eb318f01e78d0c2c96c2d66da',
    'c6af7d160170ee5ac55f48137e63ee8fac4d5b292bfc9f162bbb957f12151ff6',
    '1f38f9aecdd95d03b499f933bc7ef64f35d202e918251741f55073b788cbb4fa',
    '5fea432904b0a392f6a90f966dbc259400d0616cb285dbad71394f27b9c683ef',
    '09210f3fbc27a220cf7929a84186de9e8c0eb11ccbcb7e6d1a0613e39c9537cf',
    '0390a836fa66f051de3768af4809d756ee3b0260bbbc9ed4f469706c8e87cf41',
    'a8fa40dcb75386e8c33537fcecae2f5b1d34b749b4fdcb5ce1b418bb69ed1833',
    '7d84d1066fa2d5d941d789983446b79bc7d99b82549b3e593fb38af2083fe8e7',
    '0818c568c7c682a7625cabfdc0f8984308de54c035af8cf680e978623602802b',
    '7a3e571015c6402bde20c6988614fd4856ff0d57e54fdc992a2f4d9e383ea44e',
    '6924ebbd20aab4bcf519cae46f9f9f0dc17c322c12a19446268b1fe1fd0634b1',
    'bfa3c708ad81d958f6d685a3a23858a9ef5e5932620b5d1b8ead2360cf92577f',
    'e7ef4b56e6ef5207ad73d86d33c5b8acc99a81431bf6b30d92d6fcd910915d4b',
})


def load_local_triage_rules(store=None):
    if store is None:
        return set(), (), (), ()
    path = store.local / 'triage_rules.json'
    if not path.is_file():
        return set(), (), (), ()
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return set(), (), (), ()
    digests = {d for d in data.get('recurring_prompt_digests', []) if isinstance(d, str)}
    prefixes = tuple(p for p in data.get('operational_prefixes', []) if isinstance(p, str) and p)
    high_q = tuple(p for p in data.get('high_signal_query_terms', []) if isinstance(p, str) and p)
    high_a = tuple(p for p in data.get('high_signal_reply_terms', []) if isinstance(p, str) and p)
    return digests, prefixes, high_q, high_a


def signal_tier(row, store=None):
    """Classify a real turn into 'high' or 'shadow_low' for Plan B shadow prioritization.

    Shadow mode never auto-dismisses turns; it only orders high-signal turns first and
    records whether any shadow_low turn still yields distilled observations.
    """
    q = (row.get('user_message') or '').strip()
    a = (row.get('assistant_response') or '').strip()
    if not a and row.get('messages'):
        a = '\n'.join(m.get('text', '') for m in row['messages'] if m.get('role') == 'assistant')
    _, _, local_high_q, local_high_a = load_local_triage_rules(store)
    hit_reply = bool(HIGH_SIGNAL_REPLY.search(a) or any(term in a for term in local_high_a))
    if LOW_SIGNAL_SHORT.match(q) and not hit_reply:
        return 'shadow_low'
    hit_query = bool(HIGH_SIGNAL_QUERY.search(q) or any(term in q for term in local_high_q))
    if hit_query or hit_reply:
        return 'high'
    return 'shadow_low'


def automated(row, store=None):
    text = row['user_message'].strip()
    local_digests, local_prefixes, _, _ = load_local_triage_rules(store)
    digest = hashlib.sha256(text.encode('utf-8')).hexdigest()
    if digest in RECURRING_PROMPT_DIGESTS or digest in local_digests:
        return True
    if text.startswith(privacy.AUTOMATED) or text.lower().startswith(daily.agent_history.GENERATED_CLAUDE_PREFIXES):
        return True
    if local_prefixes and text.startswith(local_prefixes) and TIMER.search(text) and STATE.search(text):
        return True
    return bool(OPERATIONAL.search(text) and TIMER.search(text) and STATE.search(text))


def signature(row):
    # Deduplicate exact original Q+A versions within a session, never redacted text alone.
    # Separate chunks and differing assistant replies remain independently reviewable.
    return (row['source'], row['session_id'], row['content_digest'],
            hashlib.sha256(json.dumps(row['messages'], sort_keys=True).encode()).hexdigest())


def enqueue(store, rows):
    with store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        for row in rows:
            db.execute("UPDATE history_queue SET state='superseded' WHERE origin=? AND session_id=?"
                       " AND turn_index=? AND id<>? AND state IN ('pending','needs_review')",
                       (row['origin'], row['session_id'], row['turn_index'], row['id']))
            db.execute('INSERT OR IGNORE INTO history_queue'
                       '(id,origin,session_id,turn_index,turn_time,content_digest,created) VALUES (?,?,?,?,?,?,?)',
                       tuple(row[k] for k in ('id','origin','session_id','turn_index','turn_time','content_digest'))
                       + (memory.now(),))


def prepare(store, days=21, target_date=None):
    if not 1 <= days <= 3650:
        raise ValueError('Invalid review window')
    config = daily.load_config(store)
    if not config or not config['enabled']:
        raise ValueError('Existing conversation authorization must be enabled')
    today = datetime.now(memory.CST).date()
    end_date = datetime.fromisoformat(target_date).date() if target_date else today
    if end_date > today:
        raise ValueError('Review date cannot be in the future')
    since = end_date - timedelta(days=days - 1)
    with memory.worker_lock(store.local):
        rows, coverage, turns = daily.snapshot(config)
        rows = [r for r in rows if since <= history.utc_time(r['turn_time']).astimezone(memory.CST).date() <= end_date]
        rows.sort(key=lambda r: (r['turn_time'], r['id']))
        enqueue(store, rows)
        with store.connection() as db:
            states = {r['id']: r['state'] for r in db.execute('SELECT id,state FROM history_queue')}
        seen = {}
        routes = []
        for row in rows:
            if automated(row, store) or not row['messages']:
                if states[row['id']] == 'pending':
                    routes.append((row, 'out_of_scope'))
                continue
            key = signature(row)
            if key in seen:
                first = seen[key]
                # Do not consume a duplicate until the retained representative is reviewed.
                if states[first['id']] in ('distilled', 'dismissed') and states[row['id']] == 'pending':
                    routes.append((row, 'duplicate'))
            else:
                seen[key] = row
        result = {'automated_excluded': 0, 'exact_duplicates_excluded': 0}
        with store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            for row, reason in routes:
                ref = db.execute('SELECT * FROM history_queue WHERE id=?', (row['id'],)).fetchone()
                history.apply_resolution(db, ref, 'dismissed', [], reason)
                result['automated_excluded' if reason == 'out_of_scope' else 'exact_duplicates_excluded'] += 1
            remaining = {r['id']: r['state'] for r in db.execute('SELECT id,state FROM history_queue')}
        items = [r for r in seen.values() if remaining[r['id']] == 'pending']
        tiers = {r['id']: signal_tier(r, store) for r in items}
        # Plan B shadow ordering: high-signal turns first, preserve chronological order within each tier.
        items.sort(key=lambda r: (0 if tiers[r['id']] == 'high' else 1, r['turn_time'], r['id']))
        shadow_counts = Counter(tiers.values())
        by_day = Counter(history.utc_time(r['turn_time']).astimezone(memory.CST).date().isoformat() for r in items)
        manifest = {'version': 1, 'since': since.isoformat(), 'target_date': end_date.isoformat(),
                    'scanned_at': memory.now(), 'ids': [r['id'] for r in items], 'tiers': tiers,
                    'coverage': coverage, 'days': dict(sorted(by_day.items())),
                    'shadow_high': shadow_counts.get('high', 0),
                    'shadow_low': shadow_counts.get('shadow_low', 0), **result}
        memory.atomic_write(store.local / 'session_review_manifest.json', json.dumps(manifest, indent=2))
        store.render()
        return {'window_start': since.isoformat(), 'target_date': end_date.isoformat(),
                'scanned_at': manifest['scanned_at'], 'scanned_units': len(rows), 'available_turns': turns,
                'real_unique_total': len(seen),
                'real_representatives_already_reviewed': sum(remaining[r['id']] in ('distilled', 'dismissed') for r in seen.values()),
                'held_for_review': sum(remaining[r['id']] == 'needs_review' for r in seen.values()),
                'pending_unique_real_units': len(items),
                'shadow_high': manifest['shadow_high'],
                'shadow_low': manifest['shadow_low'],
                'coverage': coverage, 'days': dict(sorted(by_day.items())), **result}


def show(store, offset=0, limit=20, group_by='signal', context_days=3):
    if offset < 0 or not 1 <= limit <= 50:
        raise ValueError('Invalid page')
    if group_by not in ('signal', 'session'):
        raise ValueError('group_by must be signal or session')
    if type(context_days) is not int or not 0 <= context_days <= 30:
        raise ValueError('context_days must be between 0 and 30')
    manifest = json.loads((store.local / 'session_review_manifest.json').read_text())
    config = daily.load_config(store)
    if not config or not config['enabled']:
        raise ValueError('Conversation authorization disabled')
    all_rows = daily.snapshot(config)[0]
    lookup = {r['id']: r for r in all_rows}
    if group_by == 'signal':
        result = []
        for key in manifest['ids'][offset:offset + limit]:
            if key not in lookup:
                raise ValueError('Source changed; prepare a new manifest')
            row = lookup[key]
            result.append({'id': key, 'day': history.utc_time(row['turn_time']).astimezone(memory.CST).date().isoformat(),
                           'signal_tier': manifest.get('tiers', {}).get(key, signal_tier(row, store)),
                           'messages': row['messages']})
        return result

    # Session-grouped multi-turn workflow view with prior context turns from the last N days.
    pending_ids = set(manifest['ids'])
    for key in manifest['ids']:
        if key not in lookup:
            raise ValueError('Source changed; prepare a new manifest')
    by_session = {}
    for key in manifest['ids']:
        row = lookup[key]
        skey = (row['source'], row['session_id'])
        by_session.setdefault(skey, []).append(row)

    target_date = datetime.fromisoformat(manifest['target_date']).date()
    ctx_since = target_date - timedelta(days=context_days)
    prior_by_session = {}
    if context_days > 0:
        for row in all_rows:
            skey = (row['source'], row['session_id'])
            if skey not in by_session or row['id'] in pending_ids:
                continue
            rday = history.utc_time(row['turn_time']).astimezone(memory.CST).date()
            if ctx_since <= rday <= target_date and not automated(row, store) and row.get('messages'):
                prior_by_session.setdefault(skey, []).append(row)

    tiers = manifest.get('tiers', {})
    groups = []
    for skey, pending_rows in by_session.items():
        pending_rows.sort(key=lambda r: (r['turn_time'], r['id']))
        high_count = sum(tiers.get(r['id'], signal_tier(r, store)) == 'high' for r in pending_rows)
        first_time = pending_rows[0]['turn_time']
        prior_rows = sorted(prior_by_session.get(skey, []), key=lambda r: (r['turn_time'], r['id']))
        # Cap prior context per session to the most recent 6 turns before the earliest pending turn.
        prior_rows = [r for r in prior_rows if r['turn_time'] <= pending_rows[-1]['turn_time']][-6:]
        groups.append({
            'source': skey[0],
            'session_id': skey[1],
            'high_count': high_count,
            'pending_count': len(pending_rows),
            'first_turn_time': first_time,
            'prior_context': [{
                'id': r['id'],
                'day': history.utc_time(r['turn_time']).astimezone(memory.CST).date().isoformat(),
                'messages': r['messages'],
            } for r in prior_rows],
            'turns': [{
                'id': r['id'],
                'day': history.utc_time(r['turn_time']).astimezone(memory.CST).date().isoformat(),
                'signal_tier': tiers.get(r['id'], signal_tier(r, store)),
                'messages': r['messages'],
            } for r in pending_rows],
        })
    # Order sessions with high-signal turns first, then multi-turn sessions, then chronological.
    groups.sort(key=lambda g: (0 if g['high_count'] > 0 else 1, -g['pending_count'], g['first_turn_time']))
    return groups[offset:offset + limit]


def commit(store, payload):
    config = daily.load_config(store)
    if not config or not config['enabled']:
        raise ValueError('Conversation authorization disabled')
    manifest = json.loads((store.local / 'session_review_manifest.json').read_text())
    allowed = set(manifest['ids'])
    with memory.worker_lock(store.local):
        lookup = {r['id']: r for r in daily.snapshot(config)[0]}
        batch = []
        for item in payload['decisions']:
            key = item['id']
            if key not in allowed or key not in lookup:
                raise ValueError('Unreviewed or changed source ID')
            row = lookup[key]
            with store.connection() as db:
                ref = dict(db.execute('SELECT * FROM history_queue WHERE id=?', (key,)).fetchone())
            batch.append({'id': key, 'source': f"{row['source']}-session:{row['session_id']}", 'ref': ref})
        decisions = daily.validate_output(payload, batch)
        current = {r['id'] for r in daily.snapshot(config)[0]}
        if any(ref['id'] not in current for ref, _, _, _ in decisions):
            raise ValueError('Source changed during review')
        counts = Counter()
        run_id = uuid.uuid4().hex
        tiers = manifest.get('tiers', {})
        with store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            for ref, state, prepared, reason in decisions:
                live = db.execute('SELECT * FROM history_queue WHERE id=?', (ref['id'],)).fetchone()
                if live['state'] != 'pending':
                    raise ValueError('Source already consumed')
                counts['candidates'] += history.apply_resolution(db, live, state, prepared, reason)['inserted_candidates']
                counts[state] += 1
                if state == 'distilled' and tiers.get(ref['id']) == 'shadow_low':
                    counts['shadow_low_distilled'] += 1
            result = {'state': 'success', 'mode': 'current_session_review', 'processed': len(decisions), **counts}
            db.execute('INSERT INTO runs(id,kind,started,finished,state,detail) VALUES (?,?,?,?,?,?)',
                       (run_id, 'conversation', memory.now(), memory.now(), 'success', json.dumps(result)))
        store.render()
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('prepare', 'show', 'commit'))
    parser.add_argument('--days', type=int, default=21)
    parser.add_argument('--date', help='Pinned Beijing target date YYYY-MM-DD')
    parser.add_argument('--offset', type=int, default=0)
    parser.add_argument('--limit', type=int, default=20)
    parser.add_argument('--group-by', choices=('signal', 'session'), default='signal')
    parser.add_argument('--context-days', type=int, default=3)
    args = parser.parse_args()
    store = memory.Store(memory.ROOT)
    if args.command == 'prepare':
        result = prepare(store, args.days, args.date)
    elif args.command == 'show':
        result = show(store, args.offset, args.limit, group_by=args.group_by, context_days=args.context_days)
    else:
        import sys
        result = commit(store, json.load(sys.stdin))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
