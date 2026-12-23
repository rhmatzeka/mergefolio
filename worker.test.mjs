import {test} from 'node:test'
import assert from 'node:assert/strict'
import worker, {sync, readSnapshot} from './worker.mjs'

function item(number, state='open', merged_at=null) {
  return {number, title:'PR '+number, user:{login:'rhmatzeka'}, state,
    html_url:'https://github.com/ethereum/demo/pull/'+number, updated_at:'2026-12-23',
    pull_request:{merged_at}}
}

test('paginates and distinguishes merged PRs from other closed PRs', async()=>{
  const first=Array.from({length:100},(_,i)=>item(i+1))
  first[0]=item(1,'closed','2026-12-01')
  const writes=[]
  const env={MERGES:{put:(key,value)=>writes.push(value),get:()=>writes[0]}}
  await sync(env, async url=>{
    const page=new URL(url).searchParams.get('page')
    return Response.json({total_count:101,items:page==='1'?first:[item(101,'closed')]})
  })
  assert.equal(writes.length,1)
  const res=await worker.fetch(new Request('https://example.com/api/pulls'),env)
  const {rows}=await res.json()
  assert.equal(rows.length,101)
  assert.equal(rows.at(-1).state,'MERGED')
  assert.equal(rows[0].state,'OPEN')
  assert.equal(rows[99].state,'CLOSED')
})

test('GitHub errors and partial pages never replace the cached snapshot', async()=>{
  let writes=0
  const env={MERGES:{put:()=>writes++}}
  for(const response of [
    new Response(null,{status:403}),
    Response.json({total_count:1,incomplete_results:true,items:[item(1)]}),
    Response.json({total_count:2,items:[item(1),item(1)]}),
    Response.json({total_count:0,items:[]})
  ]) await assert.rejects(sync(env,async()=>response))
  assert.equal(writes,0)
})

test('a delayed schedule triggers recovery and still serves stale data on error', async()=>{
  const cached=JSON.stringify({synced:'2020-01-01T00:00:00Z',rows:[item(1)]})
  const env={MERGES:{get:()=>cached}}
  let calls=0
  const error=async()=>{ calls++; throw Error('offline') }
  assert.equal(await readSnapshot(env,error),cached)
  assert.equal(await readSnapshot(env,error),cached)
  assert.equal(calls,1)
})
