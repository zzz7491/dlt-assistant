/* dlt-assistant front-end (build 2026-10-18a) */
/* 纯静态前端：读取 data/dlt_history.json 与 data/recommendations.json，
   在浏览器内复算分析指标并渲染页面。无后端、无构建步骤。 */
(function () {
  "use strict";

  var FRONT_MIN = 1, FRONT_MAX = 35;
  var BACK_MIN = 1, BACK_MAX = 12;
  var BOUNDARY = 18; // 大小分界：1-17 小，18-35 大

  function pad2(n) { return String(n).padStart(2, "0"); }

  function loadJSON(path) {
    return fetch(path, { cache: "no-cache" }).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status + " @ " + path);
      return r.json();
    });
  }

  /* ---------- 分析（与 src/analyzer.py 口径一致） ---------- */
  function analyze(issues) {
    var sorted = issues.slice().sort(function (a, b) {
      return a.issue < b.issue ? -1 : a.issue > b.issue ? 1 : 0;
    });
    var n = sorted.length;

    var frontFreq = countFreq(sorted, "front", FRONT_MIN, FRONT_MAX);
    var backFreq = countFreq(sorted, "back", BACK_MIN, BACK_MAX);

    var frontHot = topN(frontFreq, 10);
    var backHot = topN(backFreq, 5);

    var frontOmit = currentOmission(sorted, "front", FRONT_MIN, FRONT_MAX);
    var backOmit = currentOmission(sorted, "back", BACK_MIN, BACK_MAX);
    var frontCold = topOmission(frontOmit, 8);
    var backCold = topOmission(backOmit, 4);

    var oddEven = {}, bigSmall = {};
    var consecIssues = 0, consecPairs = 0;
    sorted.forEach(function (it) {
      var f = it.front.slice().sort(function (a, b) { return a - b; });
      var odd = f.filter(function (x) { return x % 2 === 1; }).length;
      var oeKey = "奇" + odd + ":偶" + (5 - odd);
      oddEven[oeKey] = (oddEven[oeKey] || 0) + 1;
      var big = f.filter(function (x) { return x >= BOUNDARY; }).length;
      var bsKey = "大" + big + ":小" + (5 - big);
      bigSmall[bsKey] = (bigSmall[bsKey] || 0) + 1;
      var pairs = 0;
      for (var i = 0; i < f.length - 1; i++) if (f[i + 1] - f[i] === 1) pairs++;
      if (pairs > 0) consecIssues++;
      consecPairs += pairs;
    });

    return {
      n: n,
      firstIssue: sorted.length ? sorted[0].issue : "-",
      lastIssue: sorted.length ? sorted[sorted.length - 1].issue : "-",
      firstDate: sorted.length ? sorted[0].date : "-",
      lastDate: sorted.length ? sorted[sorted.length - 1].date : "-",
      frontHot: frontHot,
      backHot: backHot,
      frontCold: frontCold,
      backCold: backCold,
      oddEven: oddEven,
      bigSmall: bigSmall,
      consecProb: n ? consecIssues / n : 0,
      consecAvg: n ? consecPairs / n : 0
    };
  }

  function countFreq(issues, key, pmin, pmax) {
    var m = {};
    for (var i = pmin; i <= pmax; i++) m[i] = 0;
    issues.forEach(function (it) {
      it[key].forEach(function (x) { m[x] = (m[x] || 0) + 1; });
    });
    return m;
  }

  function topN(freq, N) {
    return Object.keys(freq).map(function (k) { return [parseInt(k, 10), freq[k]]; })
      .sort(function (a, b) { return b[1] - a[1]; }).slice(0, N);
  }

  function currentOmission(issues, key, pmin, pmax) {
    var cur = {};
    for (var i = pmin; i <= pmax; i++) cur[i] = 0;
    issues.forEach(function (it) {
      var s = {};
      it[key].forEach(function (x) { s[x] = true; });
      for (var j = pmin; j <= pmax; j++) {
        if (s[j]) cur[j] = 0; else cur[j]++;
      }
    });
    return cur;
  }

  function topOmission(omit, N) {
    return Object.keys(omit).map(function (k) { return [parseInt(k, 10), omit[k]]; })
      .filter(function (e) { return e[1] > 0; })
      .sort(function (a, b) { return b[1] - a[1]; }).slice(0, N);
  }

  /* ---------- 渲染 ---------- */
  function balls(nums, kind) {
    return nums.map(function (x) {
      return '<span class="ball ' + kind + '">' + pad2(x) + "</span>";
    }).join("");
  }

  /* 统计大屏渲染函数（renderHot/renderCold/renderBars）已随首页 V2 重构移除，
     对应区块迁移至 数据分析 / 趋势分析 页，本文件仅保留首页决策入口所需渲染。 */



  function renderRecommendations(container, recs) {
    var order = { "A": 1, "B": 2, "C": 3 };
    var groups = {};
    recs.forEach(function (r) {
      var prefix = (r.strategy || "").split("-")[0] || "?";
      (groups[prefix] = groups[prefix] || []).push(r);
    });
    var prefixes = Object.keys(groups).sort(function (a, b) {
      return (order[a] || 9) - (order[b] || 9);
    });
    container.innerHTML = prefixes.map(function (p) {
      var r = groups[p][0];
      var tag = (r.strategy || "").split("-").slice(1).join("-") || "娱乐型";
      return '<div class="rec-card"><h4>推荐 ' + p + '</h4>' +
        '<span class="tag">' + tag + "</span>" +
        '<div class="grp"><span class="lbl">前区</span>' + balls(r.front, "front") + "</div>" +
        '<div class="grp"><span class="lbl">后区</span>' + balls(r.back, "back") + "</div></div>";
    }).join("");
  }

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  // 命中等级映射（前端展示层，不改数据）：level 0-4 → 文案
  var HIT_LEVEL_LABELS = ["未命中", "低等级命中", "中等级命中", "高等级命中", "极高等级命中"];
  // 因子三态映射
  var FACTOR_STATUS = {
    "positive": ["✅ 正向", "#16a34a"],
    "neutral": ["⚠️ 中性", "#d97706"],
    "negative": ["❌ 负向", "#dc2626"]
  };

  // 推荐理由：兼容 String（「；」切分多行）/ Array（逐条），一律 esc 转义防注入
  // P1-1：理由缺失时显示中性占位（不编造理由；真实 explanation generator 属 P1-2）。
  function renderReason(reason) {
    var items = Array.isArray(reason)
      ? reason.map(function (s) { return String(s).trim(); }).filter(Boolean)
      : String(reason || "").split(/[；;]/).map(function (s) { return s.trim(); }).filter(Boolean);
    if (!items.length) {
      return '<span style="opacity:.6">本期推荐理由暂未生成</span>';
    }
    return items.map(function (s) {
      return '<div style="margin:2px 0;">· ' + esc(s) + "</div>";
    }).join("");
  }

  // 因子三态（positive/neutral/negative）徽标列表；无数据返回空串
  function renderFactorReview(factorReview) {
    if (!factorReview || !Object.keys(factorReview).length) return "";
    var keys = Object.keys(factorReview);
    var badges = keys.map(function (k) {
      var st = factorReview[k] || {};
      var status = st.status || "";
      var conf = FACTOR_STATUS[status] || ["· " + esc(status), "#94a3b8"];
      return '<span style="display:inline-block;padding:2px 8px;border-radius:999px;font-size:12px;' +
        'border:1px solid ' + conf[1] + ";color:" + conf[1] + '">' + esc(k) + " " + conf[0] + "</span>";
    }).join("");
    return '<div style="margin-top:10px;">' +
      '<div style="font-size:12px;color:var(--muted,#94a3b8);margin-bottom:4px;">因子回顾（相对历史中位数）</div>' +
      '<div style="display:flex;flex-wrap:wrap;gap:6px;">' + badges + "</div></div>";
  }

  // 上期推荐复盘：review.json → 首页③模块动态渲染
  // 策略长期命中统计（公开复盘）：累计期数 / 平均每期命中 / 最近 10 期逐期明细。
  // 历史「C-纯随机娱乐型」记录已按用户指令删除，后端不再返回，无需特殊处理。
  function renderPerformance(board, latest) {
    var root = document.getElementById("model-board");
    if (!root || !board || !board.windows) return;
    var names = ["均衡统计","冷热组合","AI 智能","综合评分","走势 AI","综合主推"];
    var stale = String(latest) !== board.through;
    var labels = {run2:"前区连号",run3:"三连号",back_run:"后区连号",same_tail:"同尾",two_groups:"两组连号"};
    var blocks = board.blocks || [];
    var last = blocks[blocks.length-1];
    function show(n) {
      var data = n === 0 ? last.scores : board.windows[n];
      var html = '<table style="width:100%;text-align:right;line-height:2;font-size:14px"><thead><tr><th style="text-align:left">模型</th><th>样本</th><th>前区均中</th><th>后区均中</th></tr></thead><tbody>';
      names.forEach(function(name,i) {
        var k = "ABCDEF"[i], s = data[k];
        html += '<tr><th style="text-align:left;font-weight:500">'+k+' '+name+'</th><td>'+s[0]+'</td><td>'+
          (s[0] ? (s[1]/s[0]).toFixed(2) : '—')+'</td><td>'+(s[0] ? (s[2]/s[0]).toFixed(2) : '—')+'</td></tr>';
      });
      root.querySelector("[data-scores]").innerHTML = html + '</tbody></table>';
      root.querySelectorAll("button").forEach(function(b){
        var active = Number(b.value) === n;
        b.setAttribute("aria-pressed",String(active));
        b.style.background = active ? "#6245ba" : "transparent";
        b.style.color = active ? "#fff" : "inherit";
      });
    }
    root.innerHTML = '<p class="hint">截至第 '+esc(board.through)+' 期'+(stale?' · 等待最新复盘':'')+
      '。按开奖前一日及更早留档的每路首注计算，每期平均命中个数，缺期不计零分。</p>'+
      '<div style="display:flex;gap:6px;flex-wrap:wrap"></div><div data-scores aria-live="polite"></div>'+
      '<p class="hint">最近一期缺少合格记录：'+esc(board.missing.join("、") || "无")+
      '。实验方案'+(!stale && board.upgrade==="manual_review"?"待人工复核":"继续观察")+'，不会自动替换主推。</p>';
    [10,30,50,100].concat(last?[0]:[]).forEach(function(n){
      var b=document.createElement("button");
      b.type="button"; b.value=n;
      b.style.cssText="padding:9px;border:1px solid #9186c4;border-radius:9px;cursor:pointer";
      b.textContent=n ? n+"期" : "阶段汇总 "+last.start+"–"+last.end;
      b.onclick=function(){show(n);};
      root.querySelector("div").appendChild(b);
    });
    if (board.silent && board.silent.length) {
      var warning = document.createElement("p");
      warning.textContent = board.silent.join("、")+" 连续 10 期零命中，请检查模型输入和输出。";
      root.appendChild(warning);
    }
    (board.alerts||[]).forEach(function(a){
      var p=document.createElement("p");
      p.className="hint";
      p.textContent=(a.strategy==="challenger"?"实验组":a.strategy)+" · "+labels[a.feature]+
        "偏差提醒：同期 "+a.periods+" 期，推荐 "+a.picks+" 期，实际 "+a.draws+" 期。";
      root.appendChild(p);
    });
    show(30);
  }

  function renderStrategyReviewsDLT(container, sr) {
    if (!container) return;
    if (!sr || !sr.strategies || !sr.strategies.length) {
      container.innerHTML = "<p class=\"hint\">长期命中统计积累中。</p>";
      return;
    }
    var hl = sr.hit_labels || {};
    var html = "";
    for (var i = 0; i < sr.strategies.length; i++) {
      var st = sr.strategies[i];
      var chips = "";
      for (var j = 0; j < st.recent.length; j++) {
        var r = st.recent[j];
        chips += "<span class=\"plan-chip\">" + esc(String(r.issue).slice(-3)) + ":" + r.hits + "</span>";
      }
      html += "<div class=\"match-meta\"><strong>" + esc(st.strategy) + "</strong>" +
        (st.sample_warning ? " <span class=\"hint\">（样本不足 10 期，仅供参考）</span>" : "") + "</div>" +
        "<div class=\"match-meta\">累计复盘 " + st.periods + " 期 · 平均" + esc(hl.main || "命中") +
        " " + st.avg_hits + "/期 · 平均" + esc(hl.sub || "次命中") + " " + st.avg_hits_sub + "/期</div>" +
        "<div class=\"match-meta\">最近 " + st.recent.length + " 期逐期主命中：" + (chips || "—") + "</div>";
    }
    html += "<p class=\"hint\">" + esc(sr.disclaimer || "命中统计仅为历史娱乐回顾，不代表任何预测依据。") + "</p>";
    container.innerHTML = html;
  }

  function renderReview(container, review) {
    if (!container) return;
    if (!review || review.empty === true || !review.issue) {
      container.innerHTML = '<div style="padding:6px;">📭 暂无复盘数据（待开奖后自动生成）</div>';
      return;
    }
    var rec = review.recommendation || {};
    var act = review.actual_result || {};
    var hit = review.hit_count || {};
    var ana = review.analysis || {};
    var level = typeof hit.level === "number" ? hit.level : 0;
    var levelLabel = HIT_LEVEL_LABELS[level] || "未知等级";
    var fr = renderFactorReview(ana.factor_review);
    // P0-2：无不可变发布快照（legacy/missing）时，明确告知用户这是非权威兼容复盘，
    // 不代表"当时实际购买的唯一推荐"，避免与正式复盘样式混淆。
    var legacyBanner = (review.legacy === true || review.snapshot_status === "missing")
      ? '<div style="margin:8px 0 0;padding:8px 10px;border:1px dashed #d97706;border-radius:8px;' +
        'background:#fffbeb;color:#92400e;font-size:12px;line-height:1.5;">' +
        "⚠️ 该历史期无不可变发布快照，以上为兼容展示（非权威），不代表你当时购买的唯一推荐。</div>"
      : "";

    container.innerHTML =
      '<div style="text-align:left;">' +
        '<div style="font-size:13px;color:var(--accent,#6d28d9);font-weight:600;margin-bottom:10px;">' +
          "复盘期号：" + esc(review.issue) + " 期</div>" +
        legacyBanner +
        '<div style="display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start;">' +
          '<div style="flex:1;min-width:220px;">' +
            '<div style="font-size:12px;color:var(--muted,#94a3b8);margin-bottom:4px;">🤖 AI 上期推荐 · ' +
              esc(rec.strategy || "") + "</div>" +
            '<div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;">' +
              '<span style="color:#a78bfa;font-size:12px;">前区</span>' + balls(rec.front || [], "front") +
            "</div>" +
            '<div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-top:4px;">' +
              '<span style="color:#a78bfa;font-size:12px;">后区</span>' + balls(rec.back || [], "back") +
            "</div>" +
          "</div>" +
          '<div style="flex:1;min-width:220px;">' +
            '<div style="font-size:12px;color:var(--muted,#94a3b8);margin-bottom:4px;">🎲 实际开奖</div>' +
            '<div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;">' +
              '<span style="color:#a78bfa;font-size:12px;">前区</span>' + balls(act.front || [], "front") +
            "</div>" +
            '<div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-top:4px;">' +
              '<span style="color:#a78bfa;font-size:12px;">后区</span>' + balls(act.back || [], "back") +
            "</div>" +
          "</div>" +
        "</div>" +
        '<div style="display:flex;flex-wrap:wrap;gap:12px;margin-top:12px;font-size:13px;">' +
          '<span>前区命中 <strong style="color:#f59e0b">' + (hit.front == null ? 0 : hit.front) + "</strong></span>" +
          '<span>后区命中 <strong style="color:#f59e0b">' + (hit.back == null ? 0 : hit.back) + "</strong></span>" +
          '<span>总命中 <strong style="color:#f59e0b">' + (hit.total == null ? 0 : hit.total) + "</strong></span>" +
          '<span style="display:inline-block;padding:1px 8px;border-radius:999px;font-size:12px;' +
            'border:1px solid var(--accent,#6d28d9);color:var(--accent,#6d28d9);">' + esc(levelLabel) + "</span>" +
        "</div>" +
        (typeof ana.sum_diff === "number"
          ? '<div style="margin-top:8px;font-size:13px;">和值偏差：<strong>' + ana.sum_diff +
            "</strong>　距一等奖理论距离：" + (ana.distance_score == null ? "—" : ana.distance_score) + "</div>"
          : "") +
        (review.prize && review.prize.tier
          ? '<div style="margin-top:8px;font-size:13px;">中奖等级：<strong style="color:#f59e0b">' +
            esc(review.prize.tier) + "</strong>　单注奖金：" +
            (review.prize.amount ? "¥" + Number(review.prize.amount).toLocaleString("zh-CN") : "浮动奖金（以官方公告为准）") + "</div>"
          : '<div style="margin-top:8px;font-size:13px;color:var(--muted,#94a3b8);">本期推荐未中奖</div>') +
        fr +
        '<div style="margin-top:10px;font-size:11px;color:var(--muted,#94a3b8);">' +
          esc(review.disclaimer || "复盘仅为娱乐回顾，不代表预测中奖") + "</div>" +
      "</div>";
  }

  // 下一期模型调整方向（D2.2）：next_adjustment 数组 → 方向图标 + 文本 + 理由
  var ADJUST_ICONS = { "reduce": "↓", "increase": "↑", "keep": "→" };
  function renderNextAdjustment(list) {
    if (!Array.isArray(list) || !list.length) {
      return '<span style="color:var(--muted,#94a3b8)">暂无调整建议。</span>';
    }
    return list.map(function (it) {
      var t = it && it.type ? it.type : "keep";
      var icon = ADJUST_ICONS[t] || "→";
      var reason = (it && it.reason && String(it.reason).length)
        ? '<span style="color:var(--muted,#94a3b8)">（' + esc(it.reason) + "）</span>"
        : "";
      return '<div style="margin:3px 0;font-size:13px;"><span style="display:inline-block;width:18px;' +
        'font-weight:700;color:var(--accent,#6d28d9);">' + icon + "</span>" +
        esc((it && it.text) || "") + reason + "</div>";
    }).join("");
  }

  // 策略历史表现小字（唯一推荐卡底部；数据缺失整行隐藏，不新增首页模块）
  function renderStrategyHint(container, strategyScore, primaryStrategy) {
    if (!container || !strategyScore || strategyScore.empty === true) return;
    var list = Array.isArray(strategyScore.strategies) ? strategyScore.strategies : [];
    var group = (primaryStrategy || "").split("-")[0];
    var row = null;
    for (var i = 0; i < list.length; i++) {
      if (list[i] && list[i].strategy === group) { row = list[i]; break; }
    }
    if (!row) return;
    var label = row.label || group;
    container.innerHTML = "📈 策略历史表现：" + esc(label) +
      " 当前排名第" + (row.rank == null ? "—" : row.rank) +
      "（样本 " + (row.total_count == null ? 0 : row.total_count) + " 期）";
  }

  // P0 唯一权威 primary：前端只读取 publisher 写定的 is_primary 标记（有且仅一个）。
  // 不再按 score 重排 / 不再猜 final / 不再回退 D / 不再选 first —— 正式推荐由
  // backend 决定，前端仅呈现。0 个或多个 is_primary（契约违反）→ 返回 null（fail-closed）。
  function selectPrimary(recs) {
    if (!recs || !recs.length) return null;
    var primaries = recs.filter(function (r) { return r && r.is_primary === true; });
    return primaries.length === 1 ? primaries[0] : null;
  }

  // 评分拆解（D3.3）：final_breakdown → 小字分量列表；无数据返回空串
  var BD_LABELS = {
    "base": "策略基础", "history": "历史表现", "recent": "近期表现",
    "structure": "结构贴合", "risk": "风险调整"
  };
  var STAGE_LABELS = { "cold": "冷启动", "transition": "过渡期", "stable": "稳定期" };
  function renderScoreBreakdown(b) {
    if (!b || typeof b !== "object") return "";
    var chips = ["base", "history", "recent", "structure", "risk"].map(function (k) {
      if (typeof b[k] !== "number") return "";
      return '<span style="display:inline-block;padding:1px 7px;border-radius:999px;font-size:11px;' +
        'border:1px solid rgba(167,139,250,.35);color:#c4b5fd;">' + (BD_LABELS[k] || esc(k)) +
        " " + b[k].toFixed(1) + "</span>";
    }).filter(Boolean).join("");
    var meta = [];
    if (b.stage && STAGE_LABELS[b.stage]) meta.push("样本阶段：" + STAGE_LABELS[b.stage]);
    if (b.effective_sample != null) meta.push("有效样本 " + b.effective_sample + " 期");
    if (b.degraded) meta.push("样本不足降级");
    if (b.locked_cold_start) meta.push("冷启动锁定综合评分型");
    var metaHtml = meta.length
      ? '<div style="margin-top:4px;font-size:11px;color:var(--muted,#94a3b8);">' +
        meta.map(esc).join(" · ") + "</div>"
      : "";
    if (!chips && !metaHtml) return "";
    return '<div style="margin-top:8px;padding-top:8px;border-top:1px dashed rgba(109,40,217,.25);">' +
      '<div style="font-size:11px;color:var(--muted,#94a3b8);margin-bottom:4px;">评分拆解（模型分量，非概率）</div>' +
      '<div style="display:flex;flex-wrap:wrap;gap:5px;">' + chips + "</div>" + metaHtml + "</div>";
  }

    // P1-1：普通用户唯一推荐卡。只呈现权威 primary（is_primary 恰好一个），
  // 不暴露内部 strategy ID / 不并列 A/B/C/D / 不做策略诊断。
  // 0 个或多个 is_primary → fail-closed 明确异常态，不猜一组。
  function renderPrimaryRecommendation(container, recs) {
    if (!container) return null;
    var p = selectPrimary(recs);
    if (!p) {
      container.innerHTML =
        '<div style="padding:14px;border:1px dashed var(--muted,#94a3b8);border-radius:12px;' +
        'text-align:center;font-size:14px;color:var(--muted,#94a3b8);line-height:1.6;">' +
        "📭 本期推荐数据暂不可用<br><span style='font-size:12px;'>权威推荐标记缺失（契约校验），请稍后刷新或联系维护。</span></div>";
      return null;
    }
    var issueNo = p.target_issue ? ("预测期号 " + esc(String(p.target_issue))) : "";
    var fs = (typeof p.final_score === "number") ? p.final_score
           : (typeof p.score === "number") ? p.score : null;
    var scoreHtml = (fs !== null)
      ? '<span title="综合评分为模型评价指标，不代表中奖概率">智能模型综合评分：<strong style="color:#fbbf24">' +
        fs.toFixed(1) + " / 100</strong></span>"
      : "";
    container.innerHTML =
      '<div style="border:1px solid var(--accent, #6d28d9);border-radius:14px;padding:18px;' +
      'background:linear-gradient(135deg, rgba(109,40,217,.14), rgba(109,40,217,.04));">' +
        '<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;' +
        'font-size:13px;color:#c4b5fd;letter-spacing:.5px;margin-bottom:10px;">' +
          '<span>本期唯一推荐</span>' + (issueNo ? '<span style="opacity:.7">'+issueNo+'</span>' : "") + scoreHtml +
        '</div>' +
        '<div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:6px 0;">' +
          '<span style="color:#a78bfa;font-size:13px;min-width:36px;">前区</span>' + balls(p.front || [], "front") +
        '</div>' +
        '<div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:6px 0;">' +
          '<span style="color:#a78bfa;font-size:13px;min-width:36px;">后区</span>' + balls(p.back || [], "back") +
        '</div>' +
        '<div style="margin:10px 0 0;font-size:13px;line-height:1.5;">💡 <span id="reason-root">' +
          renderReasonBlock(p) + '</span></div>' +
        '<p style="margin:8px 0 0;font-size:11px;opacity:.7;">综合评分为模型评价指标，不代表中奖概率</p>' +
        '<p style="margin:6px 0 0;font-size:12px;color:#fbbf24;">⚠️ 基于历史统计的娱乐产物，非中奖预测</p>' +
      '</div>';
    return p;
  }

  // P1-2：优先展示结构化 explanation（summary + 「查看分析依据」2~5 因子折叠），
  // 无结构化 explanation 时回退到字符串 reason。不展示内部 debug score dump，不出现 A/B/C/D。
  function renderReasonBlock(p) {
    var ex = p && p.explanation;
    var selection = '';
    if (p && typeof p.final_score === 'number' && p.final_breakdown) {
      var b = p.final_breakdown;
      selection = '本期系统对多个候选方案进行综合评估，正式单注综合评分 ' + p.final_score.toFixed(1) +
        ' / 100' + (p.final_rank ? '，候选排名第 ' + p.final_rank : '') +
        '；基础分 ' + Number(b.base || 0).toFixed(1) + '、历史表现 ' + Number(b.history || 0).toFixed(1) +
        '、近期表现 ' + Number(b.recent || 0).toFixed(1) + '、结构贴合 ' + Number(b.structure || 0).toFixed(1) +
        '。评分用于方案比较，不是中奖概率。';
    }
    if (ex && ex.summary) {
      var factors = Array.isArray(ex.factors) ? ex.factors.slice(0, 5) : [];
      var factorsHtml = factors.length
        ? '<details style="margin-top:6px;font-size:12px;">' +
            '<summary style="cursor:pointer;opacity:.75;">📋 查看分析依据（' + factors.length + '）</summary>' +
            '<div style="margin:6px 0 0;line-height:1.6;">' +
            factors.map(function (f) {
              return '<div style="margin:3px 0;"><strong>' + esc(f.label || f.type || "") +
                '</strong>　' + esc(f.detail || "") + '</div>';
            }).join("") +
            '</div></details>'
        : "";
      var statusNote = (ex.reason_status === "unavailable")
        ? '<div style="font-size:12px;opacity:.6;margin-top:4px;">本期推荐理由暂未生成</div>' : "";
      return (selection ? esc(selection) + '<details style="margin-top:8px"><summary>候选构造来源与分析依据</summary>' : '') +
        esc(ex.summary) + statusNote + factorsHtml + (selection ? '</details>' : '');
    }
    return (selection ? esc(selection) + '<br>' : '') + renderReason(p && p.reason);
  }

  /* ---------- 启动 ---------- */
  // A dated, pre-draw revision is independent of the frozen settlement ledger.
  function showRevision(v, issues, primary) {
    if (!v || v.version !== 1 || !/^\d{5}$/.test(v.issue)) return;
    function valid(p) {
      return p && ["front","back"].every(function (z) {
        var a = p[z];
        return Array.isArray(a) && a.length === (z === "front" ? 5 : 2) &&
          a.every(function (n,i) { return Number.isInteger(n) && n >= 1 &&
            n <= (z === "front" ? 35 : 12) && (!i || n > a[i-1]); });
      });
    }
    if (!valid(v.original) || !valid(v.revised)) return;
    var latest = issues[issues.length-1];
    var root = document.getElementById("primary-recommendation");
    if (!root) return;
    if (String(latest.issue) === v.issue) {
      var audit = document.getElementById("revision-result");
      if (!audit) return;
      function hits(p) {
        return ["front","back"].map(function (z) {
          return p[z].filter(function (n) { return latest[z].indexOf(n) >= 0; }).length;
        }).join(" + ");
      }
      audit.textContent = "第 " + v.issue + " 期命中对照（前区 + 后区）　原版 " +
        hits(v.original) + "　修订版 " + hits(v.revised) + "。原版用于归档结算。";
      audit.hidden = false;
      return;
    }
    if (!primary || String(primary.target_issue) !== v.issue ||
        String(latest.issue) !== v.cutoff || v.cutoff >= v.issue ||
        !["front","back"].every(function (z) {
          return JSON.stringify(primary[z]) === JSON.stringify(v.original[z]);
        })) return;
    var archive = document.createElement("details");
    archive.className = "fold";
    archive.innerHTML = "<summary>查看首发原单与原评分</summary>";
    var label = root.querySelector("div > div > span");
    if (label) label.textContent = "首发原单";
    while (root.firstChild) archive.appendChild(root.firstChild);
    root.innerHTML = '<div style="border:1px solid var(--accent,#6d28d9);border-radius:14px;padding:16px">' +
      '<strong>第 ' + v.issue + ' 期 · 开奖前修订</strong>' +
      '<div class="ball-row" style="margin:12px 0">前区 ' + balls(v.revised.front,"front") + '</div>' +
      '<div class="ball-row">后区 ' + balls(v.revised.back,"back") + '</div>' +
      '<div class="hint">按前后区分别重算重号与遗漏评分，沿用原 AI 提议重新投票。原单用于复式、原 AI 分析和归档结算，开奖后分别对照。</div></div>';
    root.after(archive);
    var heading = document.getElementById("compound-title");
    if (heading) heading.textContent = "🧩 首发原单的复式方案";
  }

  function showError(msg) {
    document.getElementById("content").hidden = true;
    var box = document.getElementById("error");
    box.hidden = false;
    document.getElementById("error-detail").textContent = "请稍后刷新页面重试。";
  }

  /* 数据档案与复盘（initArchive/fmtUpdated/probeReport）已随首页 V2 重构移除，
     该区块迁移至对应分析页；本期复盘模块以静态占位呈现，待 Phase 2 数据就绪后填充。 */



  Promise.all([
    loadJSON("./data/dlt_history.json"),
    loadJSON("./data/recommendations.json").catch(function () { return []; }),
    loadJSON("./data/review.json").catch(function () { return null; }),
    loadJSON("./data/strategy_score.json").catch(function () { return null; }),
    loadJSON("./data/strategy_reviews.json").catch(function () { return null; }),
    loadJSON("./data/draw_details.json").catch(function () { return null; })
  ]).then(function (res) {
    var history = res[0];
    var recs = res[1] || [];
    var review = res[2];
    var strategyScore = res[3];
    var strategyReviews = res[4];
    var drawDetails = res[5];
    try {
    var issues = history.issues || [];
    if (!issues.length) { showError("历史数据为空"); return; }

    var a = analyze(issues);

    /* ① 最新开奖结果（issues 最后一条 = 最新一期，仅展示） */
    var lastIssue = issues[issues.length - 1];
    document.getElementById("latest-issue").textContent = lastIssue.issue + "期";
    document.getElementById("latest-date").textContent = lastIssue.date;
    document.getElementById("latest-front").innerHTML = balls(lastIssue.front, "front");
    document.getElementById("latest-back").innerHTML = balls(lastIssue.back, "back");

    // ① 最新开奖：简短结果分析
    var fSorted = lastIssue.front.slice().sort(function (a, b) { return a - b; });
    var oddCnt = fSorted.filter(function (x) { return x % 2 === 1; }).length;
    var consecCnt = 0;
    for (var ci = 0; ci < fSorted.length - 1; ci++) {
      if (fSorted[ci + 1] - fSorted[ci] === 1) consecCnt++;
    }
    var laEl = document.getElementById("latest-analysis");
    if (laEl) {
      laEl.textContent = "前区奇偶比 " + oddCnt + ":" + (5 - oddCnt) +
        "，后区 " + lastIssue.back.join("/") +
        "；连号 " + (consecCnt > 0 ? "有 " + consecCnt + " 对" : "无") +
        "。纯历史统计，不构成预测。";
    }

    // P1-1：普通用户仅见唯一推荐卡。不再渲染 A/B/C/D 折叠网格（#recommendations），
    // 不再渲染策略诊断（renderStrategyHint / #strategy-hint）。
    // recs 为空 / 0 个或多个 is_primary → renderPrimaryRecommendation 走 fail-closed 异常态。
    /* ①b 历史开奖记录：最近 30 期，默认只显示 5 期，「查看更多」展开；
       点任意一期展开该期详细开奖公告（销售额/奖池/各奖级注数与奖金，
       数据来自官方核验的 draw_details.json，核验口径与详细开奖公告区一致） */
    var dhEl = document.getElementById("draw-history-body");
    if (dhEl) {
      var detailByIssue = {};
      ((drawDetails && drawDetails.issues) || []).forEach(function (r) {
        var h = null;
        for (var i = 0; i < issues.length; i++) {
          if (String(issues[i].issue) === String(r.issue)) { h = issues[i]; break; }
        }
        if (h && h.date === r.date &&
            JSON.stringify(h.front) === JSON.stringify(r.front) &&
            JSON.stringify(h.back) === JSON.stringify(r.back)) {
          detailByIssue[String(r.issue)] = r;
        }
      });
      var moneyY = function (n) {
        return n == null ? "待官方公布" : Number(String(n).replace(/,/g, "")).toLocaleString("zh-CN", { maximumFractionDigits: 2 }) + " 元";
      };
      var detailHtml = function (r) {
        if (!r) return '<p class="hint" style="margin:6px 0">本期开奖奖金详情待官方核验（历史缺期持续补录中）；号码见上行。</p>';
        var rows = "";
        Object.keys(r.prizes || {}).forEach(function (level) {
          var tier = r.prizes[level];
          var variants = tier.basic ? [["基本", tier.basic], ["追加", tier.additional]] : [["基本", tier]];
          variants.forEach(function (v) {
            if (!v[1]) return;
            rows += "<tr><td>" + esc(level) + " · " + v[0] + "</td><td>" + esc(v[1].winners) + "</td><td>" + esc(moneyY(v[1].per_ticket_yuan)) + "</td><td>" + esc(moneyY(v[1].total_yuan)) + "</td></tr>";
          });
        });
        return '<p style="margin:6px 0">全国销售额：<strong>' + esc(moneyY(r.sales_yuan)) + "</strong> · 滚入下期奖池：<strong>" + esc(moneyY(r.jackpot_yuan)) + "</strong><br>兑奖截止：" + esc(r.claim_deadline) + "</p>" +
          '<div style="overflow-x:auto"><table style="width:100%;min-width:480px;text-align:left"><thead><tr><th>奖级</th><th>中奖注数</th><th>每注奖金</th><th>奖金合计</th></tr></thead><tbody>' + rows + "</tbody></table></div>" +
          '<p class="hint" style="margin:4px 0">追加行仅为追加部分奖金。</p>';
      };
      var recent = issues.slice(-30).reverse();
      var rowHtml = function (it) {
        var r = detailByIssue[String(it.issue)];
        return '<details style="border-bottom:1px solid var(--accent-line,#e4d8fb)">' +
          '<summary style="display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;padding:7px 0;cursor:pointer">' +
          '<span style="font-weight:600">' + it.issue + '期</span>' +
          '<span style="color:var(--muted,#94a3b8);font-size:12px">' + it.date + '</span>' +
          '<span>' + balls(it.front, "front") + '</span>' +
          '<span>' + balls(it.back, "back") + '</span>' +
          '<span style="font-size:12px;color:var(--accent,#7c3aed)">' + (r ? "奖金详情 ▾" : "详情 ▾") + '</span></summary>' +
          '<div style="padding:2px 0 8px">' + detailHtml(r) + "</div></details>";
      };
      var firstHtml = recent.slice(0, 5).map(rowHtml).join("");
      var restHtml = recent.slice(5).map(rowHtml).join("");
      dhEl.innerHTML = firstHtml +
        (restHtml ? '<div id="draw-history-more" hidden>' + restHtml + "</div>" +
          '<button id="draw-history-toggle" type="button" style="margin-top:10px;padding:8px 18px;border-radius:8px;border:1px solid var(--accent-line,#e4d8fb);background:transparent;cursor:pointer;font-size:14px">查看更多（还有 ' + (recent.length - 5) + ' 期）</button>' : "");
      var toggleBtn = document.getElementById("draw-history-toggle");
      if (toggleBtn) {
        toggleBtn.addEventListener("click", function () {
          var more = document.getElementById("draw-history-more");
          var open = more.hidden;
          more.hidden = !open;
          toggleBtn.textContent = open ? "收起" : "查看更多（还有 " + (recent.length - 5) + " 期）";
        });
      }
    }

    var recTargetEl = document.getElementById("rec-target");
    var authPrimary = selectPrimary(recs);
    if (recTargetEl) recTargetEl.textContent = (authPrimary && authPrimary.target_issue) ? authPrimary.target_issue : "—";
    renderPrimaryRecommendation(document.getElementById("primary-recommendation"), recs);

    loadJSON("./data/dlt_revision.json").then(function (v) {
      showRevision(v, issues, authPrimary);
    }).catch(function () { /* The frozen publication remains available. */ });

    /* ③ 上期推荐复盘：review.json 动态渲染（缺失/empty → 降级占位） */
    renderReview(document.getElementById("review-placeholder"), review);
    renderStrategyReviewsDLT(document.getElementById("strategy-reviews"), strategyReviews);

    /* ③ 下一期模型调整方向（D2.2）：review 缺失/空 → 暂无建议 */
    var naBody = document.getElementById("next-adjustment-body");
    if (naBody) {
      naBody.innerHTML = renderNextAdjustment(review ? review.next_adjustment : null);
    }

    try { renderPerformance(strategyReviews && strategyReviews.performance, lastIssue.issue); }
    catch (_) { /* An unavailable scorecard must never block the recommendation. */ }
    document.getElementById("content").hidden = false;
    } catch (e) {
      showError(String(e && e.message ? e.message : e));
    }
  }).catch(function (err) {
    showError(String(err && err.message ? err.message : err));
  });
})();
