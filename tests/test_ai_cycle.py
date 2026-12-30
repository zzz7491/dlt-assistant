import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
from scripts import ai_cycle as m

BASE=Path(__file__).resolve().parent.parent
TEXT='本期依据真实数据比较组合结构与覆盖取舍，历史表现仍需持续复核，不能代表未来开奖结果。'


def fake_response(context):
    result={}
    for key in m.SECTIONS[context['kind']]:
        prefix='single_' if key=='single_reason' else 'compound_' if key=='compound_reason' else ''
        ref=next(x for x in context['evidence'] if x.startswith(prefix))
        result[key]={'text':TEXT,'evidence_ids':[ref]}
    m.validate_response(result,context)
    return {'status':'completed','model':'TEST-fixture','route':'openrouter/free','prompt_version':m.VERSION,
            'generated_at':'2026-01-01T00:00:00+00:00','input_hash':m.digest(context),'sections':result,**copy.deepcopy(context)}


def section_post(raw, model):
    """Section-aware stand-in for requests.post. Since the 2026-10-24
    section-split redesign the caller asks for one section per request, so
    answer with just that section: the OpenAI shape for /v1 routes, or one
    NDJSON line for the native /api/chat route."""
    def _post(url, **kwargs):
        payload = kwargs.get('json') or {}
        system = payload['messages'][0]['content']
        section = system.split('本请求只返回「')[1].split('」')[0]
        part = json.dumps({section: raw[section]}, ensure_ascii=False)
        resp = Mock(ok=True, status_code=200)
        if url.endswith('/api/chat'):
            resp.iter_lines.return_value = [json.dumps(
                {'model': model, 'message': {'content': part},
                 'done': True, 'done_reason': 'stop'}, ensure_ascii=False)]
        else:
            resp.json.return_value = {'model': model, 'choices': [
                {'message': {'content': part}, 'finish_reason': 'stop'}]}
        return resp
    return _post

def fixture_root(path):
    (path/'public/data').mkdir(parents=True)
    for name in ['dlt_history.json','recommendations.json','compound_recommendation.json','compound_archive.json','published_recommendations.json','draw_details.json','review.json']:
        (path/'public/data'/name).write_bytes((BASE/'public/data'/name).read_bytes())


class AICycleTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);fixture_root(self.root)
        self.patch=patch.object(m,'ROOT',self.root);self.patch.start()
        self.h=m.read('dlt_history.json')['issues'];self.recs=m.read('recommendations.json');self.c=m.read('compound_recommendation.json')
    def tearDown(self):self.patch.stop();self.temp.cleanup()
    def context(self):return m.analysis_context(self.recs,self.h,self.c,None)

    def test_current_context_real_stats_and_identities(self):
        ctx=self.context();p=next(r for r in self.recs if r.get('is_primary'))
        self.assertEqual(ctx['identity']['single'],m.numbers(p));self.assertTrue(ctx['created_before_draw'])
        self.assertEqual(ctx['history_cutoff'],self.h[-1]['issue'])
        self.assertTrue(any(x.startswith('single_') for x in ctx['evidence']))
        self.assertIn(str(m.settlement_cost(ctx['identity']['compound'])['tickets']),ctx['evidence']['compound_budget'])

    def test_future_data_or_wrong_compound_rejected(self):
        with self.assertRaises(ValueError):m.analysis_context(self.recs,self.h+[{'issue':'99999'}],self.c,None)
        c=copy.deepcopy(self.c);c['primary_fingerprint']='bad'
        with self.assertRaises(ValueError):m.analysis_context(self.recs,self.h,c,None)

    def test_all_seven_tier_conditions(self):
        expected={(5,2):1,(5,1):2,(5,0):3,(4,2):3,(4,1):4,(4,0):5,(3,2):5,(3,1):6,(2,2):6,(3,0):7,(2,1):7,(1,2):7,(0,2):7}
        for f in range(6):
            for b in range(3):self.assertEqual(m.tier(f,b,'26118'),expected.get((f,b),0))
        with self.assertRaises(ValueError):m.tier(5,2,'26013')

    def test_prize_uses_verified_notice_not_fixed_legacy(self):
        actual=self.h[-1];notice=m.read('draw_details.json')['issues'][-1]
        settled=m.settlement(m.numbers(actual),actual,notice)
        self.assertEqual(settled['prizes'][0]['tier'],'一等奖')
        self.assertEqual(settled['basic_payout_yuan'],str(notice['prizes']['一等奖']['basic']['per_ticket_yuan']))
        bad=copy.deepcopy(notice);bad['date']='1900-01-01'
        self.assertIsNone(m.settlement(m.numbers(actual),actual,bad)['basic_payout_yuan'])

    def test_compound_expansion_counts_and_budget(self):
        actual=self.h[-1];chosen=self.c['candidates'][0]
        settled=m.settlement(chosen,actual,None)
        self.assertEqual(sum(settled['matches'].values()),336)
        self.assertEqual(settled['basic_cost_yuan'],672)
        self.assertEqual(settled['all_additional_cost_yuan'],1008)

    def test_absent_pre_draw_ai_explicit(self):
        ctx=m.review_context(self.h,m.read('published_recommendations.json')['items'],[],m.read('draw_details.json')['issues'],[])
        self.assertFalse(ctx['has_pre_draw_ai']);self.assertIn('事后解读',ctx['evidence']['prior_analysis'])
        self.assertIsNone(ctx['settlement']['compound'])

    def test_corrupt_snapshot_rejected(self):
        snapshots=m.read('published_recommendations.json')['items']
        for s in snapshots:s['snapshot_hash']='bad'
        with self.assertRaises(ValueError):m.review_context(self.h,snapshots,[],[],[])

    def test_output_validation_rejects_invention_and_promises(self):
        ctx=self.context();good=fake_response(ctx)['sections']
        for text in ['出现了999次，未来走势会继续上升。','这个组合能够保证中奖，请放心购买。','这个组合能够提高中奖概率，模型具有明确分析优势。']:
            raw=copy.deepcopy(good);raw['overview']['text']=text
            with self.assertRaises(ValueError):m.validate_response(raw,ctx)
        for denial in ['不保证中奖','无法提高中奖概率','不能提升中奖概率']:
            raw=copy.deepcopy(good);raw['risk']['text']='历史统计和模型分析'+denial+'，所有推荐仅供持续观察与复核。'
            m.validate_response(raw,ctx)
        raw=copy.deepcopy(good);raw['single_reason']['evidence_ids']=['does_not_exist']
        with self.assertRaises(ValueError):m.validate_response(raw,ctx)
        raw=copy.deepcopy(good);raw['single_reason']['evidence_ids']=['compound_budget']
        with self.assertRaises(ValueError):m.validate_response(raw,ctx)

    def test_run_is_cached_and_originals_unchanged(self):
        before={p.name:p.read_bytes() for p in (self.root/'public/data').glob('*.json')}
        calls=[]
        def fn(ctx):calls.append(ctx['kind']);return fake_response(ctx)
        a=m.run(fn);b=m.run(fn)
        self.assertEqual(calls,['review','analysis']);self.assertEqual(a['analysis'],b['analysis'])
        self.assertIsNotNone(a['analysis']['previous_review'])
        self.assertEqual(a['analysis']['previous_review']['issue'],a['review']['issue'])
        for name,data in before.items():self.assertEqual(data,(self.root/'public/data'/name).read_bytes())

    def test_failed_analysis_is_retried_not_frozen(self):
        def failed(ctx):
            if ctx['kind']=='review':
                return fake_response(ctx)
            raise RuntimeError('timeout')
        a=m.run(failed)
        self.assertEqual(a['statuses']['analysis'],'timeout')
        self.assertIsNone(a['analysis'])
        b=m.run(fake_response);self.assertEqual(b['statuses']['analysis'],'completed')

    def test_failed_run_backfills_latest_completed_from_archive(self):
        # P3 验收回放：整轮失败后 ai_cycle.json 仍带归档最新 completed 产物，
        # statuses 如实记失败码（不冒充本轮成功）。
        stale_review={'status':'completed','issue':str(self.h[-1]['issue']),
                      'sections':{'next_focus':{'text':'上期复盘关注点示例，仅作分析参考使用。','evidence_ids':['draw']}}}
        stale_analysis={'status':'completed','issue':'26001',
                        'identity':{'target_issue':'26001','single':{'front':[1,2,3,4,5],'back':[1,2]},'compound':{'front':[1,2,3,4,5,6],'back':[1,2,3],'format':'6+3'}}}
        m.write('ai_cycle_archive.json',{'schema_version':1,'analyses':[stale_analysis],'reviews':[stale_review]})
        def failed(ctx):raise RuntimeError('timeout')
        out=m.run(failed)
        self.assertEqual(out['statuses']['review'],'timeout')
        self.assertEqual(out['statuses']['analysis'],'timeout')
        self.assertEqual(out['review']['issue'],str(self.h[-1]['issue']))
        self.assertEqual(out['analysis']['issue'],'26001')
        on_disk=m.read('ai_cycle.json')
        self.assertIsNotNone(on_disk['review']);self.assertIsNotNone(on_disk['analysis'])

    def test_review_failure_degrades_analysis_not_blocks(self):
        # P2 验收回放：当期复盘失败时，分析用归档最近 completed 复盘降级生成。
        latest=str(self.h[-1]['issue'])
        stale={'status':'completed','issue':latest,
               'sections':{'next_focus':{'text':'上期复盘关注点示例，仅作分析参考使用。','evidence_ids':['draw']}}}
        m.write('ai_cycle_archive.json',{'schema_version':1,'analyses':[],'reviews':[stale]})
        def fn(ctx):
            if ctx['kind']=='review':raise RuntimeError('invalid_response')
            return fake_response(ctx)
        out=m.run(fn)
        self.assertEqual(out['statuses']['review'],'invalid_response')
        self.assertEqual(out['statuses']['analysis'],'completed')
        self.assertEqual(out['degraded']['analysis'],'review_stale')
        self.assertEqual(out['analysis']['previous_review']['issue'],latest)

    def test_chinese_quantities_and_unsupported_claims_rejected(self):
        ctx=self.context()
        for text in ['本注基本投入六百七十二元，扩大组合覆盖范围但无法证明预测能力。',
                     '本方案由于号码回归均衡，显示一定分析优势但不保证中奖。',
                     '本期号码无重合，说明结构分析存在局限，后续仅供参考。']:
            raw=copy.deepcopy(fake_response(ctx)['sections'])
            raw['overview']['text']=text
            with self.assertRaises(ValueError):m.validate_response(raw,ctx)

    def test_chinese_quantity_conversion(self):
        for text,expected in [('一',1),('零四',4),('一零',10),('六百七十二',672),('一千零八',1008),('五十',50),('两百',200)]:
            self.assertEqual(m.chinese_number(text),expected)

    def test_free_router_transient_bad_endpoint_is_retried(self):
        ctx=self.context();raw=fake_response(ctx)['sections']
        good=section_post(raw,'actual/free-model:free');bad=Mock(ok=False,status_code=400)
        calls={'n':0}
        def flaky(url, **kwargs):
            calls['n']+=1
            return bad if calls['n']==1 else good(url, **kwargs)
        env={'DLT_AI_API_KEY':'TEST','DLT_AI_BASE_URL':'https://openrouter.ai/api/v1','DLT_AI_MODEL':'openrouter/free'}
        with patch.dict('os.environ',env),patch.object(m.requests,'post',side_effect=flaky) as post,patch.object(m.time,'sleep'):
            self.assertEqual(m.request_analysis(ctx)['status'],'completed')
            self.assertGreaterEqual(post.call_count,2)

    def test_canonical_period_evidence_is_attached_without_editing_ai_text(self):
        ctx=self.context();raw=fake_response(ctx)['sections']
        text='本期目标'+ctx['issue']+'期，模型评审既定方案的评分排序与结构取舍，不保证中奖。'
        raw['overview']={'text':text,'evidence_ids':['single_structure']}
        env={'DLT_AI_API_KEY':'TEST','DLT_AI_BASE_URL':'https://openrouter.ai/api/v1','DLT_AI_MODEL':'openrouter/free'}
        with patch.dict('os.environ',env),patch.object(m.requests,'post',side_effect=section_post(raw,'actual/free-model:free')):
            record=m.request_analysis(ctx)
        self.assertEqual(record['sections']['overview']['text'],text)
        self.assertIn('history_window',record['sections']['overview']['evidence_ids'])
        self.assertEqual(record['model_evidence_ids']['overview'],['single_structure'])

    def test_editorial_filter_preserves_exact_source_and_is_idempotent(self):
        ctx=self.context();record=fake_response(ctx)
        record['sections']['single_reason']['text']='模型评审既定方案的结构与评分，遗漏号码存在回补压力，历史表现无法证明预测能力。'
        original=copy.deepcopy(record);archive={}
        edited=m.audit_record(record,archive)
        self.assertNotIn('回补压力',edited['sections']['single_reason']['text'])
        self.assertEqual(archive['raw_model_records'][edited['raw_source_hash']],original)
        before=copy.deepcopy(edited)
        self.assertEqual(m.audit_record(edited,archive),before)
        self.assertEqual(edited['identity'],original['identity'])

    def test_route_base_must_be_allowlisted(self):
        env={'DLT_AI_API_KEY':'TEST','DLT_AI_BASE_URL':'https://example.com/v1','DLT_AI_MODEL':'deepseek/deepseek-chat'}
        with patch.dict('os.environ',env),patch.object(m.requests,'post') as post:
            with self.assertRaises(RuntimeError):m.request_analysis(self.context())
            post.assert_not_called()

    def test_local_route_is_accepted(self):
        ctx=self.context();raw=fake_response(ctx)['sections']
        env={'DLT_AI_API_KEY':'TEST','DLT_AI_BASE_URL':'https://ai.585351.xyz/v1','DLT_AI_MODEL':'gemma4-26b-official:latest'}
        with patch.dict('os.environ',env),patch.object(m.requests,'post',side_effect=section_post(raw,'gemma4-26b-official:latest')):
            self.assertEqual(m.request_analysis(ctx)['status'],'completed')

    def test_relay_route_is_accepted(self):
        ctx=self.context();raw=fake_response(ctx)['sections']
        env={'DLT_AI_API_KEY':'TEST','DLT_AI_BASE_URL':'https://ai.mootlsv.com:9443/v1','DLT_AI_MODEL':'qwen3.6:35b-a3b'}
        with patch.dict('os.environ',env),patch.object(m.requests,'post',side_effect=section_post(raw,'qwen3.6:35b-a3b')):
            self.assertEqual(m.request_analysis(ctx)['status'],'completed')

    def test_local_route_404_switches_to_fallback_model(self):
        # Regression 2026-12-09: the DLT_AI_MODEL secret still names the
        # retired qwen3.6:35b-a3b, deleted in the 2026-12-06 Qwen4 cutover;
        # the local route answered 404 and every analysis/review staled.
        # The cycle must switch to the production model name and complete.
        ctx=self.context();raw=fake_response(ctx)['sections']
        good=section_post(raw,m.LOCAL_MODEL_FALLBACK);not_found=Mock(ok=False,status_code=404)
        seen=[]
        def gated(url, **kwargs):
            seen.append((kwargs.get('json') or {}).get('model'))
            return not_found if seen[-1]!=m.LOCAL_MODEL_FALLBACK else good(url, **kwargs)
        env={'DLT_AI_API_KEY':'TEST','DLT_AI_BASE_URL':'https://ai.mootlsv.com:9443/v1','DLT_AI_MODEL':'qwen3.6:35b-a3b'}
        with patch.dict('os.environ',env),patch.object(m.requests,'post',side_effect=gated),patch.object(m.time,'sleep'):
            result=m.request_analysis(ctx)
        self.assertEqual(result['status'],'completed')
        self.assertEqual(result['model'],m.LOCAL_MODEL_FALLBACK)
        self.assertEqual(seen[0],'qwen3.6:35b-a3b')
        self.assertIn(m.LOCAL_MODEL_FALLBACK,seen)

    def test_local_route_fallback_also_404_fails_closed(self):
        env={'DLT_AI_API_KEY':'TEST','DLT_AI_BASE_URL':'https://ai.mootlsv.com:9443/v1','DLT_AI_MODEL':'qwen3.6:35b-a3b'}
        with patch.dict('os.environ',env),patch.object(m.requests,'post',return_value=Mock(ok=False,status_code=404)),patch.object(m.time,'sleep'):
            with self.assertRaisesRegex(RuntimeError,'^http_404$'):m.request_analysis(self.context())

    def test_review_route_completes_regression_20261101(self):
        # Regression: until 2026-11-01 validate_response was only called in
        # the analysis branch, so every review died at the return with
        # UnboundLocalError('sections') after all sections had generated;
        # the error escaped run()'s handled set and killed the cycle.
        ctx=m.review_context(self.h,m.read('published_recommendations.json')['items'],[],m.read('draw_details.json')['issues'],[])
        raw=fake_response(ctx)['sections']
        env={'DLT_AI_API_KEY':'TEST','DLT_AI_BASE_URL':'https://ai.mootlsv.com:9443/v1','DLT_AI_MODEL':'qwen3.6:35b-a3b'}
        with patch.dict('os.environ',env),patch.object(m.requests,'post',side_effect=section_post(raw,'qwen3.6:35b-a3b')):
            result=m.request_analysis(ctx)
        self.assertEqual(result['status'],'completed')
        self.assertEqual(set(result['sections']),set(m.SECTIONS['review']))

    def test_paid_route_is_accepted(self):
        ctx=self.context();raw=fake_response(ctx)['sections']
        env={'DLT_AI_API_KEY':'TEST','DLT_AI_BASE_URL':'https://openrouter.ai/api/v1','DLT_AI_MODEL':'deepseek/deepseek-chat'}
        with patch.dict('os.environ',env),patch.object(m.requests,'post',side_effect=section_post(raw,'deepseek/deepseek-chat')):
            self.assertEqual(m.request_analysis(ctx)['status'],'completed')

    def test_actual_model_retained_and_http_failure_is_sanitized(self):
        ctx=self.context();raw=fake_response(ctx)['sections']
        env={'DLT_AI_API_KEY':'TEST','DLT_AI_BASE_URL':'https://openrouter.ai/api/v1','DLT_AI_MODEL':'openrouter/free'}
        with patch.dict('os.environ',env),patch.object(m.requests,'post',side_effect=section_post(raw,'actual/free-model:free')):
            result=m.request_analysis(ctx)
        self.assertEqual(result['model'],'actual/free-model:free')
        response=Mock(ok=False,status_code=401)
        with patch.dict('os.environ',env),patch.object(m.requests,'post',return_value=response) as post:
            with self.assertRaisesRegex(RuntimeError,'^http_401$'):m.request_analysis(ctx)
            self.assertEqual(post.call_count,1)

    def test_draw_transition_reviews_actual_prior_reasons_and_carries_lesson(self):
        m.run(fake_response)
        issue=str(next(r for r in self.recs if r.get('is_primary'))['target_issue'])
        actual={'issue':issue,'date':'2026-10-17','front':[1,2,3,4,5],'back':[1,2]}
        h=self.h+[actual]
        ctx=m.review_context(h,m.read('published_recommendations.json')['items'],m.read('compound_archive.json')['items'],[],m.read('ai_cycle_archive.json')['analyses'])
        self.assertTrue(ctx['has_pre_draw_ai']);self.assertIsNotNone(ctx['prior_analysis_hash'])
        self.assertIn('prior_analysis',ctx['evidence']);self.assertIsNotNone(ctx['settlement']['compound'])
        previous=fake_response(ctx)
        new=copy.deepcopy(self.recs)
        for r in new:r['target_issue']=str(int(issue)+1)
        c=copy.deepcopy(self.c);c['target_issue']=str(int(issue)+1);c['primary_fingerprint']=m.fingerprint(next(r for r in new if r.get('is_primary')))
        following=m.analysis_context(new,h,c,previous)
        self.assertEqual(following['previous_review']['issue'],issue)
        self.assertIn(previous['sections']['next_focus']['text'],following['evidence']['previous_review'])

    def test_post_draw_analysis_is_not_misrepresented_as_prior_forecast(self):
        a=fake_response(self.context());issue=a['issue'];a['generated_at']='2026-10-18T00:00:00+00:00'
        actual={'issue':issue,'date':'2026-10-17','front':[1,2,3,4,5],'back':[1,2]}
        ctx=m.review_context(self.h+[actual],m.read('published_recommendations.json')['items'],[],[],[a])
        self.assertFalse(ctx['has_pre_draw_ai'])

    def test_corrupt_archive_is_not_reset(self):
        m.write('ai_cycle_archive.json',{'schema_version':99,'analyses':[],'reviews':[]})
        with self.assertRaises(ValueError):m.run(fake_response)
        self.assertEqual(m.read('ai_cycle_archive.json')['schema_version'],99)

if __name__=='__main__':unittest.main()


class DiagTests(unittest.TestCase):
    """P1（2026-11-17）：校验失败 reason 分类落盘，状态文件可回溯。"""

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);fixture_root(self.root)
        self.patch=patch.object(m,'ROOT',self.root);self.patch.start()
        m._DIAG_EVENTS.clear()
    def tearDown(self):self.patch.stop();self.temp.cleanup()

    def test_category_mapping(self):
        self.assertEqual(m._diag_category('unverified_numeric_overview_999'),'unverified_numeric')
        self.assertEqual(m._diag_category('unsupported_interpretation_3'),'forbidden')
        self.assertEqual(m._diag_category('invalid text length'),'length')
        self.assertEqual(m._diag_category('unverified_promise'),'promise')
        self.assertEqual(m._diag_category('http_503'),'http')
        self.assertEqual(m._diag_category('reflection_unverified_numeric'),'unverified_numeric')
        self.assertEqual(m._diag_category('json_or_schema_error'),'json_parse')

    def test_real_request_failure_records_diag(self):
        h=m.read('dlt_history.json')['issues'];recs=m.read('recommendations.json');c=m.read('compound_recommendation.json')
        ctx=m.analysis_context(recs,h,c,None)
        raw=fake_response(ctx)['sections']
        for key in raw:raw[key]['text']='本期出现了999次异常结构，评审取舍需要复核验证，不能代表未来结果走向。'
        env={'DLT_AI_API_KEY':'TEST','DLT_AI_BASE_URL':'https://openrouter.ai/api/v1','DLT_AI_MODEL':'openrouter/free'}
        with patch.dict('os.environ',env),patch.object(m.requests,'post',side_effect=section_post(raw,'actual/free-model:free')),patch.object(m.time,'sleep'):
            with self.assertRaisesRegex(RuntimeError,'invalid_response'):m.request_analysis(ctx)
        cats={e['category'] for e in m._DIAG_EVENTS}
        self.assertIn('unverified_numeric',cats)
        self.assertTrue(all(e['kind']=='analysis' for e in m._DIAG_EVENTS))

    def test_run_persists_diag_file_and_output_field(self):
        def failing(ctx):
            m.note_diag(ctx['kind'],'merged','unverified_numeric_overview_999')
            raise RuntimeError('invalid_response')
        out=m.run(failing)
        self.assertEqual(out['statuses']['review'],'invalid_response')
        self.assertEqual(out['diag']['last_failure']['category'],'unverified_numeric')
        self.assertEqual(out['diag']['counts']['review']['unverified_numeric'],1)
        diag=json.loads((self.root/'public/data/ai_cycle_diag.json').read_text())
        self.assertEqual(diag['counts']['review']['unverified_numeric'],1)
        self.assertNotIn('analysis',diag['counts'])
        self.assertEqual(diag['last_statuses']['analysis'],'awaiting_review')
        self.assertEqual(diag['last_statuses']['review'],'invalid_response')
        self.assertEqual(diag['events'][-1]['reason'],'unverified_numeric_overview_999')


class ReflectionTests(unittest.TestCase):
    """反思型复盘：程序核算错因 + 改进/验收校验 + 时间戳归属（2026-10-22）。"""

    def _record(self, pick, actual):
        return {'issue': '26120',
                'identity': {'single': {'front': pick[0], 'back': pick[1]},
                             'actual': {'front': actual[0], 'back': actual[1]}},
                'evidence': {'single_outcome': '展开1注；基本成本2元。',
                             'draw': '实际开奖', 'single_frozen': '冻结',
                             'structure_comparison': '结构'}}

    def test_causes_zone_gap_and_far_miss(self):
        rec = self._record(([3, 11, 14, 20, 24], [5, 6]), ([1, 8, 24, 26, 27], [3, 5]))
        b = m.compute_causes(rec)
        codes = {c['code'] for c in b['causes']}
        self.assertEqual(b['front_hits'], 1)
        self.assertIn('zone_gap', codes)
        self.assertIn('far_miss', codes)
        self.assertNotIn('sum_bias', codes)

    def test_causes_near_miss_back_blank_odd_even(self):
        rec = self._record(([10, 15, 20, 25, 30], [1, 2]), ([9, 17, 21, 27, 33], [11, 12]))
        codes = {c['code'] for c in m.compute_causes(rec)['causes']}
        self.assertIn('near_miss', codes)
        self.assertIn('back_blank', codes)
        self.assertIn('odd_even_mismatch', codes)

    def test_validate_reflection_accepts_and_rejects(self):
        from decimal import Decimal
        allowed = {Decimal(2), Decimal(5)}
        ok = {'improvement': '下一批推荐把和值向中部收敛，补足第三区覆盖，避免整体偏高失衡。', 'verdict': ''}
        self.assertEqual(m.validate_reflection(ok, allowed)['improvement'], ok['improvement'])
        with self.assertRaises(ValueError):
            m.validate_reflection({'improvement': '下期保证中奖，把和值向中部收敛补足覆盖。', 'verdict': ''}, allowed)
        with self.assertRaises(ValueError):
            m.validate_reflection({'improvement': '下一批推荐前区至少命中3个号，和值向中部收敛。', 'verdict': ''}, allowed)
        with self.assertRaises(ValueError):
            m.validate_reflection({'improvement': '太短', 'verdict': ''}, allowed)

    def test_resolve_prior_by_timestamp(self):
        def rev(issue, gen):
            return {'issue': issue, 'reflection': {'generated_at': gen,
                    'improvement': {'text': '改进内容示例文本，足够长度通过筛选。'}}}
        archive = {'reviews': [rev('26119', '2026-10-18T02:00:00+00:00'),
                               rev('26120', '2026-10-21T02:00:00+00:00')]}
        got = m.resolve_prior_reflection(archive, '26121', '2026-10-21 15:01:08')
        self.assertEqual(got['issue'], '26120')
        got = m.resolve_prior_reflection(archive, '26121', '2026-10-20 15:00:00')
        self.assertEqual(got['issue'], '26119')
        self.assertIsNone(m.resolve_prior_reflection({'reviews': []}, '26121', None))
