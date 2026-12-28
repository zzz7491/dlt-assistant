// Read-only history view shared by the home and trend pages.
(() => {
  const host = document.getElementById('dlt-matrix');
  if (!host) return;
  const root = host.attachShadow({mode:'open'});
  root.innerHTML = `
    <style>
      :host{display:block;min-width:0;box-sizing:border-box;contain:inline-size}
      *{box-sizing:border-box}
      header,nav,footer{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
      h2{margin:0 auto 0 0;font-size:18px;color:#153e43}
      nav{margin:12px 0;gap:5px}
      button{font:inherit;font-size:13px;font-weight:600;padding:7px 10px;border:1px solid #d7e3e3;background:white;color:#26525a;border-radius:9px;cursor:pointer}
      button[aria-pressed=true]{color:white;background:#155e59;border-color:#155e59}
      button:hover{border-color:#155e59}
      .pane{overflow:auto;max-height:min(65vh,780px);border-radius:10px;border:1px solid #d8e4e3;overscroll-behavior-x:contain}
      table{border-spacing:0;width:100%;font:12px system-ui;font-variant-numeric:tabular-nums;text-align:center;color:#275559}
      th,td{min-width:22px;padding:0;height:25px}
      th{position:sticky;background:#e5f2ef}
      thead th{top:0;z-index:2;height:32px}
      tr>:first-child{left:0;min-width:60px;box-shadow:1px 0 #cee2df;z-index:1}
      thead tr>:first-child{z-index:3}
      tr>:nth-child(37){border-left:4px solid white}
      thead tr>:nth-child(n+37){color:#9d410f;background:#ffead9}
      tbody tr:nth-child(even){background:#f2f6f5}
      tbody tr:hover{background:#fff1d9}
      tbody tr:last-child th{background:#155e59;color:white}
      td:empty:before{content:"";display:block;margin:auto;border-radius:50%;width:3px;height:3px;background:#c9d5d3}
      b,i{display:inline-block;background:#14776f;border-radius:50%;color:white}
      b{width:21px;line-height:21px;font-weight:600}
      td:nth-child(n+37) b,.orange{background:#d7651a}
      i{width:10px;height:10px;margin-right:4px}
      footer,p{color:#50686a;font-size:12px;line-height:1.6}
      footer{margin-top:9px;justify-content:space-between}
      dialog{width:98vw;max-width:1250px;max-height:98dvh;padding:14px;border:0;border-radius:16px}
      dialog::backdrop{background:#0b283bb3}
      dialog .pane{max-height:calc(96dvh - 165px)}
      @media(max-width:440px){button{padding:7px}h2{font-size:16px}}
    </style>
    <article>
      <header><h2>开奖走势图</h2><button id="expand">放大查看</button></header>
      <nav aria-label="走势图期数"><button data-n="30">30期</button><button data-n="50">50期</button><button data-n="100">100期</button><button data-n="300">300期</button></nav>
      <div class="pane" tabindex="0" role="region" aria-label="开奖记录，可横向滑动">正在读取开奖数据…</div>
      <footer><span><i></i>前区　<i class="orange"></i>后区</span><span id="range" aria-live="polite"></span></footer>
      <footer><span>最新一期在下方，左右滑动查看</span><button id="jump">看后区 →</button></footer>
    </article><dialog aria-label="放大走势图"></dialog>`;
  const el = s => root.querySelector(s);
  const pane = el('.pane'), dialog = el('dialog'), article = el('article');
  let rows, count = 30;
  const pad = n => String(n).padStart(2,'0');
  const valid = (a,n,max) => Array.isArray(a) && a.length===n && new Set(a).size===n &&
    a.every(v=>Number.isInteger(v)&&v>0&&v<=max);
  function render() {
    const data = rows.slice(-count);
    const nums = [...Array.from({length:35},(_,i)=>i+1), ...Array.from({length:12},(_,i)=>i+1)];
    const head = nums.map(n=>'<th scope="col">'+pad(n)+'</th>').join('');
    const body = data.map(d=>{
      const cells = nums.map((n,i)=>
        '<td>'+((i<35?d.front:d.back).includes(n)?'<b>'+pad(n)+'</b>':'')+'</td>');
      return '<tr><th scope="row">'+d.issue+'</th>'+cells.join('')+'</tr>';
    });
    pane.innerHTML = '<table aria-label="前区01至35，后区01至12"><thead><tr><th>期号</th>'+head+'</tr></thead><tbody>'+body.join('')+'</tbody></table>';
    el('#range').textContent = data[0].issue+' – '+data.at(-1).issue+' 期';
    root.querySelectorAll('[data-n]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.n===count));
    pane.scrollTop = pane.scrollHeight;
  }
  root.querySelectorAll('[data-n]').forEach(b=>b.onclick=()=>{
    count=+b.dataset.n;
    if(rows) render();
  });
  function sync() {
    el('#jump').hidden = pane.scrollWidth <= pane.clientWidth;
    el('#jump').textContent = pane.scrollLeft>5?'← 回前区':'看后区 →';
  }
  pane.onscroll = sync;
  el('#jump').onclick=()=>{pane.scrollLeft=pane.scrollLeft>5?0:pane.scrollWidth;};
  new ResizeObserver(()=>{pane.scrollTop=pane.scrollHeight;sync();}).observe(pane);
  el('#expand').onclick=()=>{
    if(dialog.open) return dialog.close();
    dialog.append(article);
    el('#expand').textContent='收起';
    dialog.showModal();
  };
  dialog.onclose=()=>{
    root.insertBefore(article,dialog);
    el('#expand').textContent='放大查看';
    el('#expand').focus({preventScroll:true});
    pane.scrollTop=pane.scrollHeight;
  };
  fetch('./data/dlt_history.json',{cache:'no-cache'}).then(r=>{
    if(!r.ok) throw Error('history');
    return r.json();
  }).then(({issues})=>{
    const latest=issues.slice(-300);
    if(!latest.length || !latest.every((d,i)=>/^\d{5}$/.test(d.issue) &&
      (!i || +d.issue>+latest[i-1].issue) && valid(d.front,5,35) && valid(d.back,2,12))) throw Error('invalid');
    rows=latest;
    render();
  }).catch(()=>{pane.textContent='走势图暂时无法加载，请稍后刷新。';});
})();
