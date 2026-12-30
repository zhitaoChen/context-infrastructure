from datetime import datetime
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import memory
import conversation_review as review


def row(key, question='请检查实际结果', answer='reply', session='session', digest=None, date='2026-11-09'):
    return {'id': key, 'source': 'pi', 'session_id': session, 'origin': 'fixture',
            'turn_index': int(key), 'turn_time': date + 'T12:00:00+08:00',
            'content_digest': digest or question + answer,
            'user_message': question, 'messages': [{'role': 'user', 'text': question},
                                                   {'role': 'assistant', 'text': answer}]}


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'AGENTS.md').write_text('fixture')
        self.store = memory.Store(self.root)
        self.rows = []
        self.patch1 = mock.patch.object(review.daily, 'load_config', return_value={'enabled': True})
        self.patch2 = mock.patch.object(review.daily, 'snapshot', side_effect=lambda cfg: (self.rows, {}, len(self.rows)))
        self.patch1.start(); self.patch2.start()
        self.addCleanup(self.patch1.stop); self.addCleanup(self.patch2.stop)

    def test_scheduled_prompt_excluded_real_schedule_request_preserved(self):
        auto = row('1', '继续任务#47，先读checkpoint，核对PID，每5分钟自检timer。')
        genuine = row('2', '希望定时检查失败时降低频率，你觉得怎么样？')
        self.assertTrue(review.automated(auto))
        self.assertFalse(review.automated(genuine))
        self.rows = [auto, genuine]
        result = review.prepare(self.store, 1, '2026-11-09')
        self.assertEqual(result['automated_excluded'], 1)
        self.assertEqual(result['pending_unique_real_units'], 1)

    def test_half_hour_operational_marker_requires_all_features(self):
        self.assertTrue(review.automated(row('1', '继续任务#47，先读checkpoint，半小时检查进程。')))
        self.assertFalse(review.automated(row('2', '希望每半小时自检是否合适？先读一下我的计划。')))
        self.assertFalse(review.automated(row('3', '你现在是每半个小时搞一次是吧')))

    def test_local_triage_rules_support_private_digests_and_prefixes(self):
        import hashlib

        template = '本地私有定时任务：每5分钟自检并先读checkpoint状态。'
        digest = hashlib.sha256(template.encode('utf-8')).hexdigest()
        (self.store.local / 'triage_rules.json').write_text(
            json.dumps({
                'recurring_prompt_digests': [digest],
                'operational_prefixes': ['内部巡检：'],
            }, ensure_ascii=False),
            encoding='utf-8',
        )
        self.assertTrue(review.automated(row('1', template), self.store))
        self.assertFalse(review.automated(row('2', '请帮我设置这个定时任务：' + template), self.store))
        self.assertTrue(review.automated(row('3', '内部巡检：每5分钟检查并先读checkpoint'), self.store))
        self.assertFalse(review.automated(row('4', '内部巡检：今天有什么进展？'), self.store))
        self.rows = [row('1', template), row('2', '请帮我设置这个定时任务：' + template)]
        result = review.prepare(self.store, 1, '2026-11-09')
        self.assertEqual(result['automated_excluded'], 1)
        self.assertEqual(result['pending_unique_real_units'], 1)

    def test_shadow_signal_tier_orders_high_before_low_without_skipping(self):
        low = row('1', question='好的', answer='已完成。')
        high = row('2', question='不对，以后默认发版前必须做双视口验证', answer='已定位根因并补齐E2E门禁。')
        self.rows = [low, high]
        result = review.prepare(self.store, 1, '2026-11-09')
        self.assertEqual(result['pending_unique_real_units'], 2)
        self.assertEqual(result['shadow_high'], 1)
        self.assertEqual(result['shadow_low'], 1)
        page = review.show(self.store, 0, 10)
        self.assertEqual([item['id'] for item in page], ['2', '1'])
        self.assertEqual([item['signal_tier'] for item in page], ['high', 'shadow_low'])

    def test_local_triage_rules_extend_high_signal_terms(self):
        (self.store.local / 'triage_rules.json').write_text(
            json.dumps({
                'high_signal_query_terms': ['按这个口径固化'],
                'high_signal_reply_terms': ['并发写冲突'],
            }, ensure_ascii=False),
            encoding='utf-8',
        )
        r1 = row('1', question='后续都按这个口径固化吧', answer='明白')
        r2 = row('2', question='再跑一下', answer='已定位并发写冲突并修复')
        r3 = row('3', question='普通改个颜色', answer='已修改')
        self.assertEqual(review.signal_tier(r1, self.store), 'high')
        self.assertEqual(review.signal_tier(r2, self.store), 'high')
        self.assertEqual(review.signal_tier(r3, self.store), 'shadow_low')

    def test_session_grouped_show_includes_recent_prior_context(self):
        prior = row('1', question='先把 20 个视频转成文字稿', answer='已转写并建立检查点', session='sess-a', date='2026-11-07')
        t1 = row('2', question='按批精读并去重', answer='已完成第 1 批精读', session='sess-a', date='2026-11-09')
        t2 = row('3', question='不对，总结要分成细节层和总结层', answer='已按双层结构重写', session='sess-a', date='2026-11-09')
        other = row('4', question='好的', answer='完成', session='sess-b', date='2026-11-09')
        self.rows = [prior, t1, t2, other]
        review.prepare(self.store, 1, '2026-11-09')
        grouped = review.show(self.store, 0, 10, group_by='session', context_days=3)
        self.assertEqual([g['session_id'] for g in grouped], ['sess-a', 'sess-b'])
        self.assertEqual([t['id'] for t in grouped[0]['turns']], ['2', '3'])
        self.assertEqual([p['id'] for p in grouped[0]['prior_context']], ['1'])
        self.assertEqual(grouped[1]['prior_context'], [])

    def test_recurring_fingerprint_matches_only_exact_prompt(self):
        import hashlib
        from unittest.mock import patch

        prompt = 'Synthetic recurring fixture'
        digest = hashlib.sha256(prompt.encode('utf-8')).hexdigest()
        with patch.object(review, 'RECURRING_PROMPT_DIGESTS', {digest}):
            self.assertTrue(review.automated(row('1', prompt)))
            self.assertFalse(review.automated(row('2', prompt + ' with a new request')))

    def test_no_sixteen_item_daily_limit(self):
        self.rows = [row(str(i), question=f'question {i}') for i in range(1, 81)]
        self.assertEqual(review.prepare(self.store, 1, '2026-11-09')['pending_unique_real_units'], 80)
        self.assertEqual(len(review.show(self.store, 50, 30)), 30)

    def test_repeated_query_different_reply_and_independent_session_preserved(self):
        self.rows = [row('1'), row('2'), row('3', answer='different'), row('4', session='independent')]
        result = review.prepare(self.store, 1, '2026-11-09')
        self.assertEqual(result['pending_unique_real_units'], 3)
        review.commit(self.store, {'decisions': [{'id': '1', 'decision': 'dismiss',
                                                'observations': [], 'reason': 'not_durable'}]})
        result = review.prepare(self.store, 1, '2026-11-09')
        self.assertEqual(result['exact_duplicates_excluded'], 1)
        self.assertEqual(result['pending_unique_real_units'], 2)

    def test_redacted_collision_not_deduplicated(self):
        self.rows = [row('1', digest='original-1'), row('2', digest='original-2')]
        self.assertEqual(review.prepare(self.store, 1, '2026-11-09')['pending_unique_real_units'], 2)

    def test_pinned_day_does_not_consume_other_days(self):
        self.rows = [row('1'), row('2', date='2026-11-08')]
        result = review.prepare(self.store, 1, '2026-11-09')
        self.assertEqual(result['scanned_units'], 1)
        with self.store.connection() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM history_queue').fetchone()[0], 1)

    def test_changed_source_commit_fails_without_consuming(self):
        self.rows = [row('1')]
        review.prepare(self.store, 1, '2026-11-09')
        self.rows = [row('2')]
        with self.assertRaises(ValueError):
            review.commit(self.store, {'decisions': [{'id': '1', 'decision': 'dismiss',
                                                    'observations': [], 'reason': 'not_durable'}]})
        with self.store.connection() as db:
            self.assertEqual(db.execute("SELECT state FROM history_queue WHERE id='1'").fetchone()[0], 'pending')


if __name__ == '__main__':
    unittest.main()
