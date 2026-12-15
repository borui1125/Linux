"use strict";
const el = id => document.getElementById(id);
let owner="", enabled=false;
const outcomes={pending:"等待結果",completed:"已播放",failed:"失敗",interrupted:"中斷"};
const date = d => new Date(d*1000).toLocaleString("zh-TW",{hour12:false});
async function api(path="",data){
  const opt={headers:{Authorization:"Bearer "+owner}};
  if(data!==undefined){opt.headers["Content-Type"]="application/json";opt.method="POST";opt.body=JSON.stringify(data);}
  const r=await fetch("/api/owner/friends"+path,opt),d=await r.json();
  if(!r.ok){
    if(r.status===401){owner="";el("manage").hidden=true;el("unlock").hidden=false;clearKey();}
    throw new Error(r.status===401?"管理密鑰不正確。":d.error==="invalid_expiry"?"期限須在 1 分鐘至 90 天內。":"操作未完成。");
  }
  return d;
}
function clearKey(){el("secret").value="";el("key").hidden=true;}
function li(text){const item=document.createElement("li");item.textContent=text;return item;}
async function refresh(){
  const data=await api();
  enabled=data.enabled;
  el("mode").textContent="目前："+(enabled?"已開啟":"已停用");
  el("toggle").textContent=enabled?"停用好友叫醒":"開啟好友叫醒";
  el("list").replaceChildren();
  if(!data.friends.length)el("list").append(li("目前沒有好友。"));
  for(const f of data.friends){
    const live=!f.revoked&&f.expires*1000>Date.now();
    const item=li(f.name+"｜"+(f.revoked?"已撤銷":live?"有效至 "+date(f.expires):"已到期"));
    if(live){
      const b=document.createElement("button");b.textContent="撤銷 "+f.name;b.className="alt";
      b.onclick=()=>safe(async()=>{if(confirm("撤銷 "+f.name+" 的權限？")){await api("/revoke",{id:f.id});clearKey();await refresh();}});
      item.append(b);
    }
    el("list").append(item);
  }
  el("history").replaceChildren(...data.wakes.map(w=>li(date(w.ts)+"｜"+w.name+"｜"+(outcomes[w.result]||w.result))));
  if(!data.wakes.length)el("history").append(li("尚無叫醒紀錄。"));
}
async function safe(action){el("msg").textContent="";try{await action();}catch(e){el("msg").textContent=e.message||"操作未完成。";}}
el("unlock").onsubmit=e=>{e.preventDefault();const key=el("owner").value.trim();el("owner").value="";
  safe(async()=>{owner=key;await refresh();el("manage").hidden=false;el("unlock").hidden=true;});};
el("toggle").onclick=()=>safe(async()=>{await api("/enabled",{enabled:!enabled});await refresh();});
el("refresh").onclick=()=>safe(refresh);
el("hide").onclick=clearKey;
el("create").onsubmit=e=>{e.preventDefault();safe(async()=>{
  clearKey();const seconds=Math.floor((new Date(el("expiry").value).getTime()-Date.now())/1000);
  if(!Number.isInteger(seconds)||seconds<60||seconds>90*86400)throw new Error("請選擇 1 分鐘至 90 天內的期限。");
  const f=await api("/create",{name:el("name").value,seconds});el("secret").value=f.token;el("key").hidden=false;await refresh();
});};
