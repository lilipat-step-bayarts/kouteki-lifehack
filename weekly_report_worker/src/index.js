/**
 * Unified Private Owner Report Hub (Cloudflare Workers + KV)
 * - Integrates BOTH Daily 5-Store Operations Reports AND Weekly X Viral Analysis + Yes/No Judgment
 * - Zero public pages (GET / returns 404, X-Robots-Tag: noindex, nofollow)
 * - Protected by personal passcode (HMAC-SHA256 HttpOnly cookie, 7-day device memory)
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
  if (!secret) return false;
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
    return (
      new Intl.DateTimeFormat("ja-JP", {
        timeZone: "Asia/Tokyo",
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
      }).format(d) + " JST"
    );
  } catch {
    return isoStr;
  }
}

async function getJsonKv(env, key, fallback = null) {
  const raw = await env.REPORT_KV.get(key);
  if (!raw) return fallback;
  try {
    return JSON.parse(raw);
  } catch {
    return fallback;
  }
}

async function pushToIndex(env, indexKey, item, maxLen = 30) {
  const list = (await getJsonKv(env, indexKey, [])) || [];
  const next = [item, ...list.filter((x) => x !== item)].slice(0, maxLen);
  await env.REPORT_KV.put(indexKey, JSON.stringify(next), {
    expirationTtl: REPORT_TTL_SECONDS,
  });
  return next;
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

const SHARED_CSS = `
  :root { --bg: #0f172a; --card: #1e293b; --border: #334155; --text: #f8fafc; --muted: #94a3b8; --accent: #38bdf8; }
  * { box-sizing: border-box; }
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Hiragino Sans", sans-serif; background: var(--bg); color: var(--text); margin: 0; padding: 14px 14px 64px; line-height: 1.6; }
  .wrap { max-width: 820px; margin: 0 auto; }
  .topbar { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 14px; }
  .brand { font-size: 18px; font-weight: 800; color: #f8fafc; text-decoration: none; }
  .brand small { display: block; font-size: 11px; font-weight: 500; color: var(--muted); }
  .tabs { display: flex; gap: 8px; background: #1e293b; border: 1px solid var(--border); padding: 5px; border-radius: 14px; margin-bottom: 18px; }
  .tab { flex: 1; text-align: center; padding: 10px 12px; border-radius: 10px; text-decoration: none; font-weight: 700; font-size: 14px; color: #cbd5e1; transition: background 0.15s; }
  .tab.active { background: #38bdf8; color: #0f172a; }
  .tab .dot { display: inline-block; background: #f59e0b; color: #0f172a; font-size: 11px; font-weight: 800; padding: 1px 7px; border-radius: 999px; margin-left: 6px; }
  .tab.active .dot { background: #0f172a; color: #fde047; }
  .banner { padding: 14px 16px; border-radius: 14px; margin-bottom: 16px; font-size: 14px; line-height: 1.5; }
  .banner.pending { background: #422006; border: 1px solid #f59e0b; color: #fef3c7; }
  .banner.pending a { color: #fde047; font-weight: 800; }
  .banner.approved { background: #052e16; border: 1px solid #22c55e; color: #dcfce7; }
  .banner.rejected { background: #1e293b; border: 1px solid #64748b; color: #cbd5e1; }
  .kpi-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 18px; }
  .kpi { background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 14px 12px; text-align: center; }
  .kpi span { display: block; font-size: 12px; color: var(--muted); }
  .kpi strong { font-size: 20px; color: var(--accent); }
  .archive-bar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 14px; font-size: 13px; color: var(--muted); }
  .pill { display: inline-block; padding: 4px 10px; border-radius: 999px; background: #1e293b; border: 1px solid var(--border); color: #cbd5e1; text-decoration: none; font-size: 12px; }
  .pill.active { background: #0c4a6e; border-color: #38bdf8; color: #e0f2fe; font-weight: 700; }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 18px; margin-bottom: 16px; }
  .acc-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; flex-wrap: wrap; border-bottom: 1px solid var(--border); padding-bottom: 12px; margin-bottom: 12px; }
  .acc-header h2 { font-size: 17px; margin: 0; }
  .handle { color: #38bdf8; font-size: 13px; }
  .handle a { color: #38bdf8; text-decoration: none; }
  .acc-kpis { display: flex; gap: 14px; }
  .acc-kpis div { text-align: right; }
  .acc-kpis span { display: block; font-size: 11px; color: var(--muted); }
  .acc-kpis strong { font-size: 15px; }
  .badges { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 12px; }
  .badge { background: #0c4a6e; color: #bae6fd; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; }
  .badge.new { background: #14532d; color: #86efac; }
  .badge.idle { background: #334155; color: #cbd5e1; }
  .post-item { background: #0f172a; border: 1px solid #293548; border-radius: 12px; padding: 12px; margin-bottom: 8px; }
  .post-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; font-size: 13px; margin-bottom: 6px; }
  .post-meta a { color: #38bdf8; text-decoration: none; margin-left: auto; }
  .rank { background: #f59e0b; color: #0f172a; font-weight: 800; padding: 1px 7px; border-radius: 6px; font-size: 12px; }
  .ratio { background: #14532d; color: #86efac; padding: 1px 8px; border-radius: 6px; font-size: 12px; }
  .post-text { font-size: 13px; color: #e2e8f0; white-space: pre-wrap; word-break: break-word; }
  .art-row { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; padding: 8px 10px; background: #0f172a; border: 1px solid #293548; border-radius: 10px; margin-bottom: 6px; font-size: 13px; }
  .art-row a { color: #e2e8f0; text-decoration: none; font-weight: 600; }
  .art-row a:hover { color: #38bdf8; }
  .art-date { color: var(--muted); font-size: 11px; white-space: nowrap; }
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
`;

function renderPasscodePage(actionPath, nextUrl, token = "", errorMsg = "") {
  return `<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>オーナー専用レポート認証</title>
<style>
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Hiragino Sans", sans-serif; background: #0f172a; color: #f8fafc; margin: 0; min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 20px; }
  .card { background: #1e293b; border: 1px solid #334155; border-radius: 18px; padding: 28px 24px; max-width: 390px; width: 100%; box-shadow: 0 20px 50px rgba(0,0,0,0.4); }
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
    <h1>🔒 オーナー専用レポート</h1>
    <p>日次レポート・週次バズ分析ページを開くにはパスコードを入力してください（この端末では7日間記憶されます）。</p>
    ${errorMsg ? `<div class="err">${escapeHtml(errorMsg)}</div>` : ""}
    <form method="POST" action="${escapeHtml(actionPath)}">
      <input type="hidden" name="next" value="${escapeHtml(nextUrl)}">
      ${token ? `<input type="hidden" name="t" value="${escapeHtml(token)}">` : ""}
      <input type="password" name="passcode" placeholder="パスコードを入力" autocomplete="current-password" required autofocus>
      <button type="submit">ログインしてレポートを見る</button>
    </form>
  </div>
</body>
</html>`;
}

function renderShell(title, activeTab, hasPendingWeekly, bodyHtml) {
  return `<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>${escapeHtml(title)}</title>
<style>${SHARED_CSS}</style>
</head>
<body>
  <div class="wrap">
    <div class="topbar">
      <a class="brand" href="/dashboard">
        🔒 オーナー専用 統合レポート
        <small>1〜5号店 日次運用 ＋ ソラThreads ＋ 週次X/Threadsバズ分析＆Yes/No承認</small>
      </a>
    </div>
    <nav class="tabs">
      <a class="tab ${activeTab === "daily" ? "active" : ""}" href="/dashboard?tab=daily">📰 日次レポート（毎日）</a>
      <a class="tab ${activeTab === "weekly" ? "active" : ""}" href="/dashboard?tab=weekly">
        📊 週次バズ＆Yes/No${hasPendingWeekly ? '<span class="dot">判定待ち</span>' : ""}
      </a>
    </nav>
    ${bodyHtml}
  </div>
</body>
</html>`;
}

function renderThreadsCard(threadsStatus) {
  if (!threadsStatus) {
    return `
      <section class="card">
        <div class="acc-header">
          <div>
            <h2>🧵 5号店ソラ：Threads 運用結果</h2>
            <div class="handle"><a href="https://www.threads.com/@sorajapannote" target="_blank" rel="noopener">@sorajapannote ↗</a></div>
          </div>
          <div class="acc-kpis">
            <div><span>状態</span><strong>同期待ち</strong></div>
          </div>
        </div>
        <p class="muted" style="margin:0;">まだローカルPCからThreads実績が同期されていません。ローカルPCで <code>sync_threads_report.bat</code> を実行するか、次回の09:15 / 22:15自動投稿完了後にここへ自動反映されます。</p>
      </section>`;
  }

  const recent = (threadsStatus.recent_posts || []).slice(0, 5);
  const followersTxt =
    threadsStatus.followers !== null && threadsStatus.followers !== undefined
      ? Number(threadsStatus.followers).toLocaleString()
      : "-";
  const totalViews = Number(threadsStatus.total_views || 0);
  const totalLikes = Number(threadsStatus.total_likes || 0);
  const totalReplies = Number(threadsStatus.total_replies || 0);
  const totalReposts = Number(threadsStatus.total_reposts || 0);
  const todayPosted = Number(threadsStatus.today_posted || 0);
  const totalPosted = Number(threadsStatus.total_posted || 0);

  const badgeHtml =
    todayPosted > 0
      ? `<span class="badge new">🧵 本日 +${todayPosted}投稿</span>`
      : `<span class="badge idle">本日投稿 0件</span>`;

  const postRows = recent.length
    ? recent
        .map((p) => {
          const stats = [];
          if (Number(p.views || 0) > 0) stats.push(`👀 ${Number(p.views).toLocaleString()}`);
          stats.push(`❤️ ${Number(p.likes || 0)}`);
          stats.push(`💬 ${Number(p.replies || 0)}`);
          if (Number(p.reposts || 0) > 0) stats.push(`🔁 ${Number(p.reposts)}`);
          const labelText = (p.text || p.title || p.slug || "(投稿)").replace(/\s+/g, " ").trim();
          return `
            <div class="post-item">
              <div class="post-meta">
                <span>${stats.join(" / ")}</span>
                ${p.posted_at ? `<span class="art-date">${escapeHtml(String(p.posted_at).slice(0, 16).replace("T", " "))}</span>` : ""}
                ${p.url ? `<a href="${escapeHtml(p.url)}" target="_blank" rel="noopener">Threads投稿 ↗</a>` : ""}
              </div>
              <div class="post-text">${escapeHtml(labelText.slice(0, 130))}${labelText.length > 130 ? "…" : ""}</div>
            </div>`;
        })
        .join("")
    : `<p class="muted">直近のThreads投稿データはまだありません。</p>`;

  return `
    <section class="card" style="border-color:#0ea5e9;">
      <div class="acc-header">
        <div>
          <h2>🧵 5号店ソラ：Threads 運用結果</h2>
          <div class="handle"><a href="${escapeHtml(threadsStatus.profile_url || "https://www.threads.com/@sorajapannote")}" target="_blank" rel="noopener">@${escapeHtml(threadsStatus.handle || "sorajapannote")} ↗</a> ／ 最終同期: ${escapeHtml(formatJst(threadsStatus.updated_at))}</div>
        </div>
        <div class="acc-kpis">
          <div><span>フォロワー</span><strong>${followersTxt}</strong></div>
          <div><span>累計投稿</span><strong>${totalPosted}件</strong></div>
          <div><span>直近反応</span><strong>❤️${totalLikes} / 💬${totalReplies}</strong></div>
        </div>
      </div>
      <div class="badges">
        ${badgeHtml}
        ${totalViews > 0 ? `<span class="badge">👀 直近合計 ${totalViews.toLocaleString()} 表示</span>` : ""}
        ${totalReposts > 0 ? `<span class="badge">🔁 再投稿 ${totalReposts}</span>` : ""}
      </div>
      <div class="muted" style="margin-bottom:6px;font-weight:700;">直近のThreads投稿（自動リプライURL付き）</div>
      ${postRows}
    </section>`;
}

function renderDailyContent(dailyReport, dailyDates, selectedDate, latestWeekly, threadsStatus = null) {
  const pendingBanner =
    latestWeekly && latestWeekly.status === "pending"
      ? `<div class="banner pending">🟡 <strong>今週の週次バズレポート（${escapeHtml(latestWeekly.week_label || "")}）が Yes / No 判定待ちです</strong> → <a href="/dashboard?tab=weekly">判定ページへ移動 ↗</a></div>`
      : "";

  const archiveBar =
    dailyDates && dailyDates.length
      ? `<div class="archive-bar"><span>日付切替:</span>${dailyDates
          .slice(0, 14)
          .map(
            (d) =>
              `<a class="pill ${d === selectedDate ? "active" : ""}" href="/dashboard?tab=daily&date=${encodeURIComponent(d)}">${escapeHtml(d)}</a>`
          )
          .join("")}</div>`
      : "";

  if (!dailyReport) {
    return `${pendingBanner}${archiveBar}${renderThreadsCard(threadsStatus)}<div class="card"><h2>📰 日次レポート待機中</h2><p class="muted">まだ日次レポートが同期されていません。次回の自動記事生成（GitHub Actions）完了後、ここに1〜5号店の公開記事数・本日の新着記事一覧が自動で届きます。</p></div>`;
  }

  const stores = dailyReport.stores || [];
  const storeCards = stores
    .map((s) => {
      const todayArts = s.today_articles || [];
      const recentArts = (s.recent_articles || []).slice(0, 3);
      const badge = s.updated_today
        ? `<span class="badge new">🆕 本日 +${todayArts.length}記事公開</span>`
        : `<span class="badge idle">本日新規なし</span>`;
      const listToShow = todayArts.length ? todayArts : recentArts;
      const label = todayArts.length ? "本日公開された記事" : "直近の記事";
      const rows = listToShow
        .map(
          (a) => `
          <div class="art-row">
            <a href="${escapeHtml(a.url || s.site_url || "#")}" target="_blank" rel="noopener">${escapeHtml(a.title || a.slug || "(無題)")} ↗</a>
            <span class="art-date">${escapeHtml(a.date || "")}</span>
          </div>`
        )
        .join("");
      return `
      <section class="card">
        <div class="acc-header">
          <div>
            <h2>${escapeHtml(s.name)}</h2>
            <div class="handle"><a href="${escapeHtml(s.site_url || "#")}" target="_blank" rel="noopener">${escapeHtml(s.site_url || "")} ↗</a>${s.x_handle ? ` ／ @${escapeHtml(s.x_handle)}` : ""}</div>
          </div>
          <div class="acc-kpis">
            <div><span>累計記事</span><strong>${Number(s.total_articles || 0)}件</strong></div>
            <div><span>本日新着</span><strong>+${todayArts.length}</strong></div>
          </div>
        </div>
        <div class="badges">${badge}</div>
        <div class="muted" style="margin-bottom:6px;font-weight:700;">${label}</div>
        ${rows || '<p class="muted">記事データなし</p>'}
      </section>`;
    })
    .join("");

  return `
    ${pendingBanner}
    ${archiveBar}
    <div class="kpi-grid">
      <div class="kpi"><span>対象日</span><strong>${escapeHtml(dailyReport.date_jst || selectedDate || "-")}</strong></div>
      <div class="kpi"><span>本日の新着公開</span><strong>+${Number(dailyReport.today_new_count || 0)}記事</strong></div>
      <div class="kpi"><span>全5店舗 累計記事</span><strong>${Number(dailyReport.total_articles || 0)}件</strong></div>
    </div>
    <p class="muted" style="margin:-8px 0 14px;">最終同期: ${escapeHtml(formatJst(dailyReport.updated_at))}${dailyReport.run_note ? ` ／ ${escapeHtml(dailyReport.run_note)}` : ""}</p>
    ${renderThreadsCard(threadsStatus)}
    ${storeCards}
  `;
}

function renderWeeklyContent(report, token, weeklyIds = []) {
  const archiveBar =
    weeklyIds && weeklyIds.length > 1
      ? `<div class="archive-bar"><span>過去の週:</span>${weeklyIds
          .slice(0, 8)
          .map(
            (id) =>
              `<a class="pill ${report && id === report.report_id ? "active" : ""}" href="/dashboard?tab=weekly&report_id=${encodeURIComponent(id)}">${escapeHtml(id)}</a>`
          )
          .join("")}</div>`
      : "";

  if (!report) {
    return `${archiveBar}<div class="card"><h2>📊 週次バズレポート待機中</h2><p class="muted">まだ週次バズレポートが届いていません。毎週土曜 09:05 JST（またはローカルPCの run_weekly_report_now.bat 実行時）に全4アカウントの分析と Yes / No 判定カードがここに表示されます。</p></div>`;
  }

  const status = report.status || "pending";
  const accounts = report.accounts || {};
  const strategy = report.proposed_strategy || {};
  const recaps = report.recap_drafts || {};
  const summary = report.summary || {};
  const effectiveToken = token || report.token || "";

  let statusBanner = "";
  if (status === "pending") {
    statusBanner = `<div class="banner pending">🟡 判定待ち（対象週: ${escapeHtml(report.week_label || "-")}）— 下部の「Yes / No」ボタンで今週の改善実施を判断してください</div>`;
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
            `<span class="badge">${escapeHtml(v.label)} (+${Math.round((v.avg_with / Math.max(v.avg_without, 1) - 1) * 100)}%)</span>`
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
          <input type="hidden" name="t" value="${escapeHtml(effectiveToken)}">
          <input type="hidden" name="decision" value="yes">
          <button type="submit" class="btn-yes">✅ Yes（改善を実施する）</button>
        </form>
        <form method="POST" action="/r/${encodeURIComponent(report.report_id)}/decide">
          <input type="hidden" name="t" value="${escapeHtml(effectiveToken)}">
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
        <input type="hidden" name="t" value="${escapeHtml(effectiveToken)}">
        <input type="hidden" name="decision" value="yes">
        <button type="submit" class="btn-yes small">✅ やっぱり Yes に変更して改善を実施する</button>
      </form>
    </div>`
      : "";

  return `
    ${archiveBar}
    ${statusBanner}
    <div class="kpi-grid">
      <div class="kpi"><span>全アカウント合計PV</span><strong>${Number(summary.total_views || 0).toLocaleString()}</strong></div>
      <div class="kpi"><span>分析対象投稿数</span><strong>${Number(summary.total_posts || 0)}件</strong></div>
      <div class="kpi"><span>今週の最注目</span><strong>${escapeHtml(summary.mvp_account || "-")}</strong></div>
    </div>
    <p class="muted" style="margin:-8px 0 14px;">対象週: ${escapeHtml(report.week_label || "-")} ／ 作成: ${escapeHtml(formatJst(report.created_at))}</p>
    ${accountCards}
    ${decisionBlock}
  `;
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
      return jsonResponse({ ok: true, service: "viral-report-hub", features: ["daily", "weekly", "yes_no", "threads"] });
    }

    // --- API: Upload Threads status & metrics (Local PC threads_browser_bot.py -> Worker) ---
    if (path === "/api/threads-status" && request.method === "POST") {
      if (!checkBearerAuth(request, env)) {
        return jsonResponse({ error: "Unauthorized" }, 401);
      }
      const body = await request.json();
      const accountKey = String(body.account_key || "store5_sora").replace(/[^a-zA-Z0-9_-]/g, "");
      const record = {
        ...body,
        account_key: accountKey,
        updated_at: body.updated_at || new Date().toISOString(),
      };
      await env.REPORT_KV.put(`threads:${accountKey}`, JSON.stringify(record), {
        expirationTtl: REPORT_TTL_SECONDS,
      });
      return jsonResponse({
        ok: true,
        account_key: accountKey,
        dashboard_url: `${url.origin}/dashboard?tab=daily`,
      });
    }

    // --- API: Upload DAILY report (GitHub Actions daily.yml -> Worker) ---
    if (path === "/api/daily-report" && request.method === "POST") {
      if (!checkBearerAuth(request, env)) {
        return jsonResponse({ error: "Unauthorized" }, 401);
      }
      const body = await request.json();
      const dateJst = body.date_jst || new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10);
      const record = {
        ...body,
        date_jst: dateJst,
        updated_at: body.updated_at || new Date().toISOString(),
      };
      await env.REPORT_KV.put(`daily:${dateJst}`, JSON.stringify(record), {
        expirationTtl: REPORT_TTL_SECONDS,
      });
      await pushToIndex(env, "daily_dates", dateJst, 30);
      return jsonResponse({
        ok: true,
        date_jst: dateJst,
        dashboard_url: `${url.origin}/dashboard?tab=daily&date=${encodeURIComponent(dateJst)}`,
      });
    }

    // --- API: Upload WEEKLY report (Local PC -> Worker) ---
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
      await pushToIndex(env, "weekly_ids", reportId, 20);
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
      const report = await getJsonKv(env, `report:${latestId}`);
      if (!report) {
        return jsonResponse({ has_pending_execution: false, reason: "report_not_found" });
      }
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
      const report = await getJsonKv(env, `report:${reportId}`);
      if (!report) return jsonResponse({ error: "not_found" }, 404);
      report.local_x_executed = true;
      report.executed_at = new Date().toISOString();
      report.execution_summary = body.summary || "";
      await env.REPORT_KV.put(`report:${reportId}`, JSON.stringify(report), {
        expirationTtl: REPORT_TTL_SECONDS,
      });
      return jsonResponse({ ok: true, report_id: reportId, executed_at: report.executed_at });
    }

    // --- Unified Dashboard Unlock: POST /dashboard/unlock ---
    if (path === "/dashboard/unlock" && request.method === "POST") {
      const form = await request.formData();
      const passcode = String(form.get("passcode") || "");
      const nextUrl = String(form.get("next") || "/dashboard");
      const safeNext = nextUrl.startsWith("/") && !nextUrl.startsWith("//") ? nextUrl : "/dashboard";
      if (!timingSafeEqual(passcode, env.VIEW_PASSCODE)) {
        return htmlResponse(
          renderPasscodePage("/dashboard/unlock", safeNext, "", "パスコードが正しくありません。"),
          403
        );
      }
      const cookie = await createSessionCookie(env.API_SECRET);
      return new Response(null, {
        status: 303,
        headers: {
          ...BASE_HEADERS,
          Location: safeNext,
          "Set-Cookie": cookie,
        },
      });
    }

    // --- Unified Owner Dashboard: GET /dashboard (Daily + Weekly tabs) ---
    if (path === "/dashboard" && request.method === "GET") {
      const authed = await isAuthenticated(request, env.API_SECRET);
      if (!authed) {
        return htmlResponse(renderPasscodePage("/dashboard/unlock", path + url.search), 200);
      }
      const tab = url.searchParams.get("tab") === "weekly" ? "weekly" : "daily";
      const latestWeeklyId = await env.REPORT_KV.get("latest_report_id");
      const latestWeekly = latestWeeklyId ? await getJsonKv(env, `report:${latestWeeklyId}`) : null;
      const hasPendingWeekly = Boolean(latestWeekly && latestWeekly.status === "pending");
      const threadsStatus = await getJsonKv(env, "threads:store5_sora", null);

      if (tab === "weekly") {
        const weeklyIds = (await getJsonKv(env, "weekly_ids", [])) || [];
        const targetId = url.searchParams.get("report_id") || latestWeeklyId;
        const report = targetId ? await getJsonKv(env, `report:${targetId}`) : null;
        let bodyHtml = renderWeeklyContent(report, report?.token || "", weeklyIds);
        if (!report || !report.accounts || !report.accounts.store5_sora_threads) {
          bodyHtml += renderThreadsCard(threadsStatus);
        }
        return htmlResponse(renderShell("週次X/Threadsバズ分析＆Yes/No", "weekly", hasPendingWeekly, bodyHtml), 200);
      }

      const dailyDates = (await getJsonKv(env, "daily_dates", [])) || [];
      const selectedDate = url.searchParams.get("date") || dailyDates[0] || "";
      const dailyReport = selectedDate ? await getJsonKv(env, `daily:${selectedDate}`) : null;
      const bodyHtml = renderDailyContent(dailyReport, dailyDates, selectedDate, latestWeekly, threadsStatus);
      return htmlResponse(renderShell("日次レポート（1〜5号店＋ソラThreads）", "daily", hasPendingWeekly, bodyHtml), 200);
    }

    // --- Private Direct Weekly Report Link from Email: GET /r/:id?t=:token ---
    const viewMatch = path.match(/^\/r\/([A-Za-z0-9_-]+)$/);
    if (viewMatch && request.method === "GET") {
      const reportId = viewMatch[1];
      const token = url.searchParams.get("t") || "";
      const report = await getJsonKv(env, `report:${reportId}`);
      if (!report || !timingSafeEqual(token, report.token)) {
        return htmlResponse("Not Found", 404);
      }
      const authed = await isAuthenticated(request, env.API_SECRET);
      if (!authed) {
        return htmlResponse(
          renderPasscodePage(`/r/${encodeURIComponent(reportId)}/unlock`, path + url.search, token),
          200
        );
      }
      const weeklyIds = (await getJsonKv(env, "weekly_ids", [])) || [];
      const bodyHtml = renderWeeklyContent(report, token, weeklyIds);
      return htmlResponse(
        renderShell(`週次Xバズ分析 (${report.week_label || ""})`, "weekly", report.status === "pending", bodyHtml),
        200
      );
    }

    // --- Private Weekly Report Unlock: POST /r/:id/unlock ---
    const unlockMatch = path.match(/^\/r\/([A-Za-z0-9_-]+)\/unlock$/);
    if (unlockMatch && request.method === "POST") {
      const reportId = unlockMatch[1];
      const form = await request.formData();
      const token = String(form.get("t") || "");
      const passcode = String(form.get("passcode") || "");
      const report = await getJsonKv(env, `report:${reportId}`);
      if (!report || !timingSafeEqual(token, report.token)) {
        return htmlResponse("Not Found", 404);
      }
      if (!timingSafeEqual(passcode, env.VIEW_PASSCODE)) {
        return htmlResponse(
          renderPasscodePage(
            `/r/${encodeURIComponent(reportId)}/unlock`,
            `/r/${encodeURIComponent(reportId)}?t=${encodeURIComponent(token)}`,
            token,
            "パスコードが正しくありません。"
          ),
          403
        );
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

    // --- Private Weekly Report Decision: POST /r/:id/decide ---
    const decideMatch = path.match(/^\/r\/([A-Za-z0-9_-]+)\/decide$/);
    if (decideMatch && request.method === "POST") {
      const reportId = decideMatch[1];
      const form = await request.formData();
      const token = String(form.get("t") || "");
      const decision = String(form.get("decision") || "").toLowerCase();
      const report = await getJsonKv(env, `report:${reportId}`);
      if (!report || !timingSafeEqual(token, report.token)) {
        return htmlResponse("Not Found", 404);
      }
      const authed = await isAuthenticated(request, env.API_SECRET);
      if (!authed) {
        return htmlResponse(
          renderPasscodePage(
            `/r/${encodeURIComponent(reportId)}/unlock`,
            `/r/${encodeURIComponent(reportId)}?t=${encodeURIComponent(token)}`,
            token,
            "セッションが切れました。再度パスコードを入力してください。"
          ),
          403
        );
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
