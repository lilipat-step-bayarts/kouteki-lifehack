/**
 * Private Weekly X Viral Report Hub (Cloudflare Workers + KV)
 * - Zero public pages (GET / returns 404, X-Robots-Tag: noindex, nofollow)
 * - Double-protected: per-report random token + personal passcode (HttpOnly cookie)
 * - Safe POST-only Yes/No judgment (immune to email link pre-fetchers)
 * - Triggers GitHub repository_dispatch on "Yes" + exposes status API for local PC X execution
 */

const GITHUB_REPO = "lilipat-step-bayarts/kouteki-lifehack";
const REPORT_TTL_SECONDS = 60 * 60 * 24 * 90; // 90 days
const COOKIE_NAME = "vrh_session";
const COOKIE_MAX_AGE = 60 * 60 * 24 * 7; // 7 days

const BASE_HEADERS = {
  "X-Robots-Tag": "noindex, nofollow, noarchive, nosnippet",
  "Referrer-Policy": "no-referrer",
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "DENY",
  "Cache-Control": "no-store",
};

function htmlResponse(html, status = 200, extraHeaders = {}) {
  return new Response(html, {
    status,
    headers: {
      ...BASE_HEADERS,
      "Content-Type": "text/html; charset=utf-8",
      ...extraHeaders,
    },
  });
}

function jsonResponse(obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: {
      ...BASE_HEADERS,
      "Content-Type": "application/json; charset=utf-8",
    },
  });
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function timingSafeEqual(a, b) {
  const s1 = String(a ?? "");
  const s2 = String(b ?? "");
  const enc = new TextEncoder();
  const b1 = enc.encode(s1);
  const b2 = enc.encode(s2);
  if (b1.length !== b2.length || b1.length === 0) return false;
  let diff = 0;
  for (let i = 0; i < b1.length; i++) {
    diff |= b1[i] ^ b2[i];
  }
  return diff === 0;
}

function randomHex(bytes = 24) {
  const arr = new Uint8Array(bytes);
  crypto.getRandomValues(arr);
  return Array.from(arr, (b) => b.toString(16).padStart(2, "0")).join("");
}

async function hmacSign(secret, message) {
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey(
    "raw",
    enc.encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const sig = await crypto.subtle.sign("HMAC", key, enc.encode(message));
  return Array.from(new Uint8Array(sig), (b) => b.toString(16).padStart(2, "0")).join("");
}

async function createSessionCookie(secret) {
  const exp = Math.floor(Date.now() / 1000) + COOKIE_MAX_AGE;
  const payload = `ok.${exp}`;
  const sig = await hmacSign(secret, payload);
  return `${COOKIE_NAME}=${payload}.${sig}; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age=${COOKIE_MAX_AGE}`;
}

async function isAuthenticated(request, secret) {
  const cookieHeader = request.headers.get("Cookie") || "";
  const match = cookieHeader.match(new RegExp(`(?:^|;\\s*)${COOKIE_NAME}=([^;]+)`));
  if (!match) return false;
  const parts = match[1].split(".");
  if (parts.length !== 3) return false;
  const [tag, expStr, sig] = parts;
  const exp = Number(expStr);
  if (tag !== "ok" || !Number.isFinite(exp) || exp < Math.floor(Date.now() / 1000)) {
    return false;
  }
  const expected = await hmacSign(secret, `${tag}.${expStr}`);
  return timingSafeEqual(sig, expected);
}

function checkBearerAuth(request, env) {
  const auth = request.headers.get("Authorization") || "";
  if (!auth.startsWith("Bearer ")) return false;
  const token = auth.slice(7).trim();
  return timingSafeEqual(token, env.API_SECRET);
}

function formatJst(isoStr) {
  if (!isoStr) return "-";
  try {
    const d = new Date(isoStr);
    return new Intl.DateTimeFormat("ja-JP", {
      timeZone: "Asia/Tokyo",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    }).format(d) + " JST";
  } catch {
    return isoStr;
  }
}

async function triggerGitHubDispatch(env, report) {
  if (!env.GITHUB_DISPATCH_TOKEN) {
    return { triggered: false, reason: "GITHUB_DISPATCH_TOKEN not set (will sync via local PC)" };
  }
  try {
    const res = await fetch(`https://api.github.com/repos/${GITHUB_REPO}/dispatches`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.GITHUB_DISPATCH_TOKEN}`,
        Accept: "application/vnd.github+json",
        "User-Agent": "viral-report-hub-worker",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        event_type: "apply_viral_strategy",
        client_payload: {
          report_id: report.report_id,
          week_label: report.week_label || "",
          approved_at: report.decided_at || new Date().toISOString(),
          proposed_strategy: report.proposed_strategy || {},
        },
      }),
    });
    if (res.status === 204 || res.ok) {
      return { triggered: true, status: res.status };
    }
    const errText = await res.text();
    return { triggered: false, status: res.status, reason: errText.slice(0, 200) };
  } catch (e) {
    return { triggered: false, reason: String(e) };
  }
}

function renderPasscodePage(reportId, token, errorMsg = "") {
  return `<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>専用レポート認証</title>
<style>
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Hiragino Sans", sans-serif; background: #0f172a; color: #f8fafc; margin: 0; min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 20px; }
  .card { background: #1e293b; border: 1px solid #334155; border-radius: 18px; padding: 28px 24px; max-width: 380px; width: 100%; box-shadow: 0 20px 50px rgba(0,0,0,0.4); }
  h1 { font-size: 20px; margin: 0 0 8px; }
  p { color: #94a3b8; font-size: 14px; margin: 0 0 20px; line-height: 1.6; }
  input[type="password"] { width: 100%; box-sizing: border-box; padding: 14px 16px; border-radius: 12px; border: 1px solid #475569; background: #0f172a; color: #fff; font-size: 18px; letter-spacing: 2px; margin-bottom: 14px; }
  button { width: 100%; padding: 14px; border-radius: 12px; border: none; background: #38bdf8; color: #0f172a; font-weight: 700; font-size: 16px; cursor: pointer; }
  button:hover { background: #7dd3fc; }
  .err { background: #7f1d1d; color: #fecaca; padding: 10px 12px; border-radius: 10px; font-size: 13px; margin-bottom: 14px; }
</style>
</head>
<body>
  <div class="card">
    <h1>🔒 管理者専用バズレポート</h1>
    <p>本人確認のためパスコードを入力してください（この端末では7日間記憶されます）。</p>
    ${errorMsg ? `<div class="err">${escapeHtml(errorMsg)}</div>` : ""}
    <form method="POST" action="/r/${encodeURIComponent(reportId)}/unlock">
      <input type="hidden" name="t" value="${escapeHtml(token)}">
      <input type="password" name="passcode" placeholder="パスコードを入力" autocomplete="current-password" required autofocus>
      <button type="submit">レポートを開く</button>
    </form>
  </div>
</body>
</html>`;
}

function renderReportPage(report, token) {
  const status = report.status || "pending";
  const accounts = report.accounts || {};
  const strategy = report.proposed_strategy || {};
  const recaps = report.recap_drafts || {};
  const summary = report.summary || {};

  let statusBanner = "";
  if (status === "pending") {
    statusBanner = `<div class="banner pending">🟡 判定待ち — 下部の「Yes / No」ボタンで今週の改善実施を判断してください</div>`;
  } else if (status === "approved") {
    const execText = report.local_x_executed
      ? `✅ X分析投稿 完了（${escapeHtml(formatJst(report.executed_at))}）`
      : `⏳ ローカルPCの次回自動チェック（最大1時間以内）でX分析投稿を自動実行します`;
    const ghText = report.github_dispatch?.triggered
      ? `✅ 次週のGemini記事・X投稿生成プロンプトへ自動反映済み`
      : `⏳ ローカル同期にて勝ちパターンを反映します`;
    statusBanner = `<div class="banner approved">
      <strong>✅ Yes（承認済み）</strong> — ${escapeHtml(formatJst(report.decided_at))}<br>
      <small>${ghText} ／ ${execText}</small>
    </div>`;
  } else {
    statusBanner = `<div class="banner rejected">
      <strong>❌ No（今週は見送り）</strong> — ${escapeHtml(formatJst(report.decided_at))}<br>
      <small>記事生成ロジックの変更およびX分析投稿は一切実施しません。</small>
    </div>`;
  }

  const accountCards = Object.entries(accounts)
    .map(([key, acc]) => {
      const a = acc.analysis || {};
      const topPosts = (a.top_posts || []).slice(0, 3);
      const topHtml = topPosts.length
        ? topPosts
            .map(
              (p, idx) => `
          <div class="post-item">
            <div class="post-meta">
              <span class="rank">#${idx + 1}</span>
              <strong>${Number(p.views || 0).toLocaleString()} PV</strong>
              <span class="ratio">平均比 ${p.pv_ratio ?? "-"}倍</span>
              <span>❤️ ${p.likes || 0} / 🔁 ${p.retweets || 0}</span>
              ${p.url ? `<a href="${escapeHtml(p.url)}" target="_blank" rel="noopener">元投稿 ↗</a>` : ""}
            </div>
            <div class="post-text">${escapeHtml((p.text || "").slice(0, 140))}${(p.text || "").length > 140 ? "…" : ""}</div>
          </div>`
            )
            .join("")
        : `<p class="muted">今週の収集データはまだありません。</p>`;

      const features = a.feature_insights || {};
      const featureBadges = Object.entries(features)
        .filter(([, v]) => v && v.avg_with > v.avg_without && v.count_with > 0)
        .map(
          ([, v]) =>
            `<span class="badge">${escapeHtml(v.label)} (+${Math.round(((v.avg_with / Math.max(v.avg_without, 1)) - 1) * 100)}%)</span>`
        )
        .join("");

      const accStrategy = (strategy.accounts || {})[key] || {};
      const recap = recaps[key] || {};

      return `
      <section class="card">
        <div class="acc-header">
          <div>
            <h2>${escapeHtml(acc.name || key)}</h2>
            <div class="handle">@${escapeHtml(acc.handle || "")}</div>
          </div>
          <div class="acc-kpis">
            <div><span>平均PV</span><strong>${Number(a.avg_views || 0).toLocaleString()}</strong></div>
            <div><span>最高PV</span><strong>${Number(a.max_views || 0).toLocaleString()}</strong></div>
            <div><span>最適時間</span><strong>${escapeHtml(a.best_hour_jst || "-")}</strong></div>
          </div>
        </div>
        ${featureBadges ? `<div class="badges">${featureBadges}</div>` : ""}
        <div class="posts">${topHtml}</div>
        ${
          accStrategy.directive
            ? `<div class="proposal-box">
                <div class="proposal-title">💡 Yes時のプロンプト改善案</div>
                <p>${escapeHtml(accStrategy.directive)}</p>
              </div>`
            : ""
        }
        ${
          recap.main_text
            ? `<details class="recap-details">
                <summary>📝 Yes時にXへ自動投稿される分析投稿を見る</summary>
                <div class="recap-preview">
                  <div class="recap-label">親投稿（URLなし）</div>
                  <pre>${escapeHtml(recap.main_text)}</pre>
                  ${
                    recap.reply_text
                      ? `<div class="recap-label">自動リプライ（記事・元投稿URL）</div><pre>${escapeHtml(recap.reply_text)}</pre>`
                      : ""
                  }
                </div>
              </details>`
            : ""
        }
      </section>`;
    })
    .join("");

  const decisionBlock =
    status === "pending"
      ? `
    <div class="judge-card" id="judge">
      <h2>🎯 今週の改善を実施しますか？</h2>
      <p><strong>Yes</strong> を押すと、①各店舗の次週Gemini記事・X投稿生成プロンプトへ勝ちパターンを反映し、②承認済みのバズ分析投稿をローカルPC経由でXへ自動投稿します。<br><strong>No</strong> を押すと何も変更・投稿しません。</p>
      <div class="btn-row">
        <form method="POST" action="/r/${encodeURIComponent(report.report_id)}/decide">
          <input type="hidden" name="t" value="${escapeHtml(token)}">
          <input type="hidden" name="decision" value="yes">
          <button type="submit" class="btn-yes">✅ Yes（改善を実施する）</button>
        </form>
        <form method="POST" action="/r/${encodeURIComponent(report.report_id)}/decide">
          <input type="hidden" name="t" value="${escapeHtml(token)}">
          <input type="hidden" name="decision" value="no">
          <button type="submit" class="btn-no">❌ No（今週は何もしない）</button>
        </form>
      </div>
    </div>`
      : status === "rejected"
      ? `
    <div class="judge-card muted-card">
      <p>今週は見送り（No）として記録されています。気が変わった場合のみ以下から承認に切り替えられます。</p>
      <form method="POST" action="/r/${encodeURIComponent(report.report_id)}/decide">
        <input type="hidden" name="t" value="${escapeHtml(token)}">
        <input type="hidden" name="decision" value="yes">
        <button type="submit" class="btn-yes small">✅ やっぱり Yes に変更して改善を実施する</button>
      </form>
    </div>`
      : "";

  return `<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>週次Xバズ分析レポート (${escapeHtml(report.week_label || "")})</title>
<style>
  :root { --bg: #0f172a; --card: #1e293b; --border: #334155; --text: #f8fafc; --muted: #94a3b8; }
  * { box-sizing: border-box; }
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Hiragino Sans", sans-serif; background: var(--bg); color: var(--text); margin: 0; padding: 16px 14px 60px; line-height: 1.6; }
  .wrap { max-width: 780px; margin: 0 auto; }
  header { margin-bottom: 16px; }
  header h1 { font-size: 22px; margin: 0 0 4px; }
  header .sub { color: var(--muted); font-size: 13px; }
  .banner { padding: 14px 16px; border-radius: 14px; margin-bottom: 18px; font-size: 14px; line-height: 1.5; }
  .banner.pending { background: #422006; border: 1px solid #f59e0b; color: #fef3c7; }
  .banner.approved { background: #052e16; border: 1px solid #22c55e; color: #dcfce7; }
  .banner.rejected { background: #1e293b; border: 1px solid #64748b; color: #cbd5e1; }
  .kpi-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 18px; }
  .kpi { background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 14px 12px; text-align: center; }
  .kpi span { display: block; font-size: 12px; color: var(--muted); }
  .kpi strong { font-size: 20px; color: #38bdf8; }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 18px; margin-bottom: 16px; }
  .acc-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; flex-wrap: wrap; border-bottom: 1px solid var(--border); padding-bottom: 12px; margin-bottom: 12px; }
  .acc-header h2 { font-size: 17px; margin: 0; }
  .handle { color: #38bdf8; font-size: 13px; }
  .acc-kpis { display: flex; gap: 14px; }
  .acc-kpis div { text-align: right; }
  .acc-kpis span { display: block; font-size: 11px; color: var(--muted); }
  .acc-kpis strong { font-size: 15px; }
  .badges { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 12px; }
  .badge { background: #0c4a6e; color: #bae6fd; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; }
  .post-item { background: #0f172a; border: 1px solid #293548; border-radius: 12px; padding: 12px; margin-bottom: 8px; }
  .post-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; font-size: 13px; margin-bottom: 6px; }
  .post-meta a { color: #38bdf8; text-decoration: none; margin-left: auto; }
  .rank { background: #f59e0b; color: #0f172a; font-weight: 800; padding: 1px 7px; border-radius: 6px; font-size: 12px; }
  .ratio { background: #14532d; color: #86efac; padding: 1px 8px; border-radius: 6px; font-size: 12px; }
  .post-text { font-size: 13px; color: #e2e8f0; white-space: pre-wrap; word-break: break-word; }
  .proposal-box { background: #172554; border: 1px solid #3b82f6; border-radius: 12px; padding: 12px 14px; margin-top: 12px; }
  .proposal-title { font-size: 13px; font-weight: 700; color: #93c5fd; margin-bottom: 4px; }
  .proposal-box p { margin: 0; font-size: 13px; color: #eff6ff; }
  .recap-details { margin-top: 10px; }
  .recap-details summary { cursor: pointer; font-size: 13px; color: #cbd5e1; font-weight: 600; }
  .recap-preview { background: #0f172a; border-radius: 10px; padding: 12px; margin-top: 8px; }
  .recap-label { font-size: 11px; color: #94a3b8; margin-top: 6px; font-weight: 700; }
  .recap-preview pre { margin: 4px 0 8px; white-space: pre-wrap; word-break: break-word; font-family: inherit; font-size: 13px; color: #f1f5f9; }
  .judge-card { background: linear-gradient(135deg, #1e293b, #0f172a); border: 2px solid #38bdf8; border-radius: 18px; padding: 22px 18px; margin-top: 22px; }
  .judge-card.muted-card { border-color: #475569; }
  .judge-card h2 { margin: 0 0 8px; font-size: 19px; }
  .judge-card p { margin: 0 0 18px; font-size: 14px; color: #cbd5e1; }
  .btn-row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
  @media (max-width: 560px) { .btn-row { grid-template-columns: 1fr; } .kpi-grid { grid-template-columns: 1fr; } }
  .btn-yes, .btn-no { width: 100%; padding: 16px; border-radius: 14px; border: none; font-size: 16px; font-weight: 800; cursor: pointer; }
  .btn-yes { background: #22c55e; color: #052e16; }
  .btn-yes:hover { background: #4ade80; }
  .btn-yes.small { padding: 12px; font-size: 14px; }
  .btn-no { background: #334155; color: #f8fafc; border: 1px solid #64748b; }
  .btn-no:hover { background: #475569; }
  .muted { color: var(--muted); font-size: 13px; }
</style>
</head>
<body>
  <div class="wrap">
    <header>
      <h1>📊 週次Xバズ分析レポート</h1>
      <div class="sub">対象週: ${escapeHtml(report.week_label || "-")} ／ 作成: ${escapeHtml(formatJst(report.created_at))}</div>
    </header>

    ${statusBanner}

    <div class="kpi-grid">
      <div class="kpi"><span>全アカウント合計PV</span><strong>${Number(summary.total_views || 0).toLocaleString()}</strong></div>
      <div class="kpi"><span>分析対象投稿数</span><strong>${Number(summary.total_posts || 0)}件</strong></div>
      <div class="kpi"><span>今週の最注目</span><strong>${escapeHtml(summary.mvp_account || "-")}</strong></div>
    </div>

    ${accountCards}

    ${decisionBlock}
  </div>
</body>
</html>`;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname;

    if (path === "/robots.txt") {
      return new Response("User-agent: *\nDisallow: /\n", {
        headers: { ...BASE_HEADERS, "Content-Type": "text/plain; charset=utf-8" },
      });
    }

    if (path === "/health") {
      return jsonResponse({ ok: true, service: "viral-report-hub" });
    }

    // --- API: Upload weekly report (Local PC -> Worker) ---
    if (path === "/api/report" && request.method === "POST") {
      if (!checkBearerAuth(request, env)) {
        return jsonResponse({ error: "Unauthorized" }, 401);
      }
      const body = await request.json();
      const reportId = body.report_id || `wk_${Date.now()}_${randomHex(4)}`;
      const token = randomHex(24);
      const record = {
        ...body,
        report_id: reportId,
        token,
        status: "pending",
        created_at: body.created_at || new Date().toISOString(),
        decided_at: null,
        local_x_executed: false,
        executed_at: null,
        github_dispatch: null,
      };
      await env.REPORT_KV.put(`report:${reportId}`, JSON.stringify(record), {
        expirationTtl: REPORT_TTL_SECONDS,
      });
      await env.REPORT_KV.put("latest_report_id", reportId, {
        expirationTtl: REPORT_TTL_SECONDS,
      });
      const reportUrl = `${url.origin}/r/${encodeURIComponent(reportId)}?t=${token}`;
      return jsonResponse({ ok: true, report_id: reportId, url: reportUrl });
    }

    // --- API: Check pending approved execution (Local PC polls this) ---
    if (path === "/api/pending-approval" && request.method === "GET") {
      if (!checkBearerAuth(request, env)) {
        return jsonResponse({ error: "Unauthorized" }, 401);
      }
      const latestId = url.searchParams.get("report_id") || (await env.REPORT_KV.get("latest_report_id"));
      if (!latestId) {
        return jsonResponse({ has_pending_execution: false, reason: "no_reports" });
      }
      const raw = await env.REPORT_KV.get(`report:${latestId}`);
      if (!raw) {
        return jsonResponse({ has_pending_execution: false, reason: "report_not_found" });
      }
      const report = JSON.parse(raw);
      const hasPending = report.status === "approved" && !report.local_x_executed;
      return jsonResponse({
        has_pending_execution: hasPending,
        report_id: report.report_id,
        week_label: report.week_label || "",
        status: report.status,
        decided_at: report.decided_at,
        local_x_executed: Boolean(report.local_x_executed),
        github_dispatch: report.github_dispatch,
        proposed_strategy: hasPending ? report.proposed_strategy || {} : undefined,
        recap_drafts: hasPending ? report.recap_drafts || {} : undefined,
      });
    }

    // --- API: Mark local X recap execution completed ---
    if (path === "/api/mark-executed" && request.method === "POST") {
      if (!checkBearerAuth(request, env)) {
        return jsonResponse({ error: "Unauthorized" }, 401);
      }
      const body = await request.json();
      const reportId = body.report_id || (await env.REPORT_KV.get("latest_report_id"));
      if (!reportId) return jsonResponse({ error: "report_id required" }, 400);
      const raw = await env.REPORT_KV.get(`report:${reportId}`);
      if (!raw) return jsonResponse({ error: "not_found" }, 404);
      const report = JSON.parse(raw);
      report.local_x_executed = true;
      report.executed_at = new Date().toISOString();
      report.execution_summary = body.summary || "";
      await env.REPORT_KV.put(`report:${reportId}`, JSON.stringify(report), {
        expirationTtl: REPORT_TTL_SECONDS,
      });
      return jsonResponse({ ok: true, report_id: reportId, executed_at: report.executed_at });
    }

    // --- Private Report Page: GET /r/:id?t=:token ---
    const viewMatch = path.match(/^\/r\/([A-Za-z0-9_-]+)$/);
    if (viewMatch && request.method === "GET") {
      const reportId = viewMatch[1];
      const token = url.searchParams.get("t") || "";
      const raw = await env.REPORT_KV.get(`report:${reportId}`);
      if (!raw) return htmlResponse("Not Found", 404);
      const report = JSON.parse(raw);
      if (!timingSafeEqual(token, report.token)) {
        return htmlResponse("Not Found", 404);
      }
      const authed = await isAuthenticated(request, env.API_SECRET);
      if (!authed) {
        return htmlResponse(renderPasscodePage(reportId, token), 200);
      }
      return htmlResponse(renderReportPage(report, token), 200);
    }

    // --- Private Report Unlock: POST /r/:id/unlock ---
    const unlockMatch = path.match(/^\/r\/([A-Za-z0-9_-]+)\/unlock$/);
    if (unlockMatch && request.method === "POST") {
      const reportId = unlockMatch[1];
      const form = await request.formData();
      const token = String(form.get("t") || "");
      const passcode = String(form.get("passcode") || "");
      const raw = await env.REPORT_KV.get(`report:${reportId}`);
      if (!raw) return htmlResponse("Not Found", 404);
      const report = JSON.parse(raw);
      if (!timingSafeEqual(token, report.token)) {
        return htmlResponse("Not Found", 404);
      }
      if (!timingSafeEqual(passcode, env.VIEW_PASSCODE)) {
        return htmlResponse(renderPasscodePage(reportId, token, "パスコードが正しくありません。"), 403);
      }
      const cookie = await createSessionCookie(env.API_SECRET);
      return new Response(null, {
        status: 303,
        headers: {
          ...BASE_HEADERS,
          Location: `/r/${encodeURIComponent(reportId)}?t=${encodeURIComponent(token)}`,
          "Set-Cookie": cookie,
        },
      });
    }

    // --- Private Report Decision: POST /r/:id/decide ---
    const decideMatch = path.match(/^\/r\/([A-Za-z0-9_-]+)\/decide$/);
    if (decideMatch && request.method === "POST") {
      const reportId = decideMatch[1];
      const form = await request.formData();
      const token = String(form.get("t") || "");
      const decision = String(form.get("decision") || "").toLowerCase();
      const raw = await env.REPORT_KV.get(`report:${reportId}`);
      if (!raw) return htmlResponse("Not Found", 404);
      const report = JSON.parse(raw);
      if (!timingSafeEqual(token, report.token)) {
        return htmlResponse("Not Found", 404);
      }
      const authed = await isAuthenticated(request, env.API_SECRET);
      if (!authed) {
        return htmlResponse(renderPasscodePage(reportId, token, "セッションが切れました。再度パスコードを入力してください。"), 403);
      }
      if (decision !== "yes" && decision !== "no") {
        return htmlResponse("Bad Request", 400);
      }

      if (decision === "yes") {
        report.status = "approved";
        report.decided_at = new Date().toISOString();
        report.github_dispatch = await triggerGitHubDispatch(env, report);
      } else {
        report.status = "rejected";
        report.decided_at = new Date().toISOString();
      }

      await env.REPORT_KV.put(`report:${reportId}`, JSON.stringify(report), {
        expirationTtl: REPORT_TTL_SECONDS,
      });

      return new Response(null, {
        status: 303,
        headers: {
          ...BASE_HEADERS,
          Location: `/r/${encodeURIComponent(reportId)}?t=${encodeURIComponent(token)}`,
        },
      });
    }

    return htmlResponse("Not Found", 404);
  },
};
