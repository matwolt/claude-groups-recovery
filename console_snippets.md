# DevTools console snippets

Open the app's **Developer Tools** (enable Developer mode first), go to the **Console**
tab. If pasting is blocked, type `allow pasting` + Enter once.

> All snippets read/replay **your own** account data via the app's own API. They do not
> touch chat contents.

---

## 1. interceptor — capture the request + find your ORG_ID

Paste, Enter. Then drag **one** chat into any group.

```js
(() => {
  window.__caught = [];
  const hdr = h => { if(!h) return null; if(h instanceof Headers){const o={};h.forEach((v,k)=>o[k]=v);return o;} return h; };
  const keep = (m,u,b) => ((m||'GET').toUpperCase()!=='GET') || /group|scope|assign|cg-|customGroup/i.test((u||'')+' '+(typeof b==='string'?b:''));
  const of = window.fetch;
  window.fetch = function(...a){
    try{
      const url = typeof a[0]==='string'?a[0]:(a[0]&&a[0].url);
      const opt = a[1]||(a[0]&&typeof a[0]==='object'?a[0]:{});
      const method=(opt&&opt.method)||'GET', body=opt&&opt.body;
      if(keep(method,url,body)){ window.__caught.push({method,url,headers:hdr(opt&&opt.headers),body:typeof body==='string'?body:'[nonstr]'}); console.log('CAUGHT',method,url); }
    }catch(e){}
    return of.apply(this,a);
  };
  const X=window.XMLHttpRequest, oo=X.prototype.open, os=X.prototype.send;
  X.prototype.open=function(m,u){this.__m=m;this.__u=u;return oo.apply(this,arguments);};
  X.prototype.send=function(b){ try{ if(keep(this.__m,this.__u,b)){ window.__caught.push({method:this.__m,url:this.__u,body:typeof b==='string'?b:'[nonstr]'}); console.log('CAUGHT',this.__m,this.__u); }}catch(e){} return os.apply(this,arguments); };
  return 'interceptor active — now drag ONE chat into a group.';
})()
```

Then:

```js
JSON.stringify(window.__caught.filter(c => c.method !== 'GET'), null, 2)
```

Look for a `PUT /api/claude_code/organizations/<ORG_ID>/user_settings`. The
`<ORG_ID>` (a UUID) is what you pass to `gen_put_snippet.py --org`. The body should
contain `customGroups` / `customGroupAssignments` — that confirms the format.

---

## 2. backup-current — save your current server state before restoring (rollback)

After step 1 captured at least one `PUT`, its body **is** your current state.
Save it so you can put it back if needed:

```js
copy(window.__caught.filter(c=>c.method==='PUT').slice(-1)[0].body)   // now in clipboard — paste into a text file
```

To roll back later, PUT that saved body again (same URL, `content-type: application/json`).

---

## 3. read — inspect current groups (optional, read-only)

```js
(() => {
  const raw = localStorage.getItem('dframe-store'); if(!raw) return 'no dframe-store';
  const s = JSON.parse(raw).state || {};
  return JSON.stringify({
    groups: (s.customGroups||[]).map(g=>g.name),
    assignments: Object.keys(s.customGroupAssignments||{}).length,
    groupBy: s.groupByByMode
  }, null, 2);
})()
```
