// Only the scheduled job and the very first request need to query GitHub.
const key = 'upstream-v1'
const query = 'is:pr is:public author:rhmatzeka -user:rhmatzeka -repo:ruddypp/slb sort:updated-desc'

export async function sync(env, request = fetch) {
  const rows = new Map()
  let total
  for (let page = 1; ; page++) {
    const params = new URLSearchParams({q: query, per_page: 100, page})
    const res = await request('https://api.github.com/search/issues?' + params, {
      headers: {'User-Agent': 'mergefolio-rahmateka', Accept: 'application/vnd.github+json'},
      signal: AbortSignal.timeout(15000)
    })
    if (!res.ok) throw Error('GitHub Search HTTP ' + res.status)
    const data = await res.json()
    total ??= data.total_count
    if (!Number.isInteger(total) || !total || total > 1000 || data.incomplete_results ||
        total !== data.total_count || !data.items.length) throw Error('Incomplete GitHub results')
    for (const item of data.items) {
      const {html_url: url, title, updated_at: updatedAt, pull_request: pr} = item
      const match = /^https:\/\/github\.com\/([\w.-]+\/[\w.-]+)\/pull\/(\d+)$/.exec(url)
      if (!match || !pr || !Object.hasOwn(pr, 'merged_at') || !title || !updatedAt ||
          item.user.login.toLowerCase() !== 'rhmatzeka') throw Error('Invalid PR')
      const state = pr.merged_at ? 'MERGED' : item.state.toUpperCase()
      rows.set(url, {repo: match[1], number: item.number, title, state, date: pr.merged_at || updatedAt})
    }
    if (page * 100 >= total) break
  }
  if (rows.size !== total) throw Error('Missing or duplicate PRs')
  const snapshot = JSON.stringify({
    synced: new Date().toISOString(),
    rows: [...rows.values()].sort((a,b) => b.date.localeCompare(a.date))
  })
  await env.MERGES.put(key, snapshot)
  return snapshot
}

// Limit recovery requests within each Worker isolate if the scheduler is delayed.
let retryAfter = 0
export async function readSnapshot(env, request = fetch) {
  const cached = await env.MERGES.get(key)
  if (!cached) return sync(env, request)
  const now = Date.now()
  if (now - Date.parse(JSON.parse(cached).synced) > 360000 && now >= retryAfter) {
    retryAfter = now + 60000
    try {
      return await sync(env, request)
    } catch {
      // Keep serving the last complete snapshot during rate limits or outages.
    }
  }
  return cached
}

export default {
  async scheduled(event, env) {
    await sync(env)
  },
  async fetch(request, env) {
    if (new URL(request.url).pathname !== '/api/pulls') return new Response(null, {status:404})
    const body = await readSnapshot(env)
    return new Response(body, {headers:{
      'Content-Type':'application/json; charset=utf-8',
      'Cache-Control':'public, max-age=30, stale-if-error=86400'
    }})
  }
}
