"use strict";
const el = id => document.getElementById(id);
const api = (which, body) => fetch("/api/friend/" + which, body === undefined ? {} :
  {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
const text = {
  invalid_token:"密鑰無效或已過期。", disabled:"主人目前暫停了好友叫醒。",
  sign_in:"登入已失效，請重新輸入密鑰。", cooldown:"正在播放或還在冷卻，請稍後再試。",
  global_limit:"剛剛已叫醒多次，請稍後再試。",traffic_limit:"請稍後再試。",playback_failed:"叫醒失敗。"
};
let pending;
function show(signed, enabled) {
  el("sign").hidden = signed; el("panel").hidden = !signed;
  el("wake").disabled = !enabled;
}
async function refresh() {
  const r = await api("session");
  if (r.status === 401) {show(false,false); el("msg").textContent="請輸入好友密鑰。"; return;}
  if (!r.ok) throw new Error();
  const state = await r.json(); show(true,state.enabled);
  el("msg").textContent=state.enabled ? "" : text.disabled;
}
let signing=false;
el("sign").onsubmit=async e=>{
  e.preventDefault();
  if(signing)return;
  signing=true;
  const token=el("token").value.trim();
  el("token").value="";
  try {
    const r=await api("login",{token}), d=await r.json();
    if(r.ok){show(true,d.enabled);el("msg").textContent=d.enabled?"已登入。":text.disabled;}
    else el("msg").textContent=text[d.error]||"登入失敗。";
  } catch {el("msg").textContent="連線失敗，請稍後再試。";}
  finally{signing=false;}
};
async function watchResult(id) {
  const status = {completed:"叫醒完成，已播放。", failed:"指令已收到，但播放失敗。", interrupted:"播放中斷，沒有自動重送。"};
  for (let i=0;i<12;i++) {
    await new Promise(resolve=>setTimeout(resolve,2500));
    if (el("panel").hidden) return;
    const r=await api("result",{request_id:id});
    if (r.status===401) {show(false,false);el("msg").textContent=text.sign_in;return;}
    if (!r.ok) return;
    const d=await r.json();
    if (status[d.result]) {el("msg").textContent=status[d.result];return;}
  }
  el("msg").textContent="指令已送出，尚未確認播放結果。";
}
el("wake").onclick=async()=>{
  el("wake").disabled=true;
  let enabled=true;
  pending ||= crypto.randomUUID();
  try {
    const id=pending;
    const r=await api("wake",{request_id:id}),d=await r.json();
    if(r.ok){
      pending=null;
      el("msg").textContent=d.result==="failed"?"這次叫醒失敗。":d.result==="interrupted"?"上次叫醒中斷，沒有重送。":d.duplicate?"這次指令已處理，沒有再播放。":"已送出叫醒指令。";
      if (d.result==="pending") await watchResult(id);
    } else {
      // Keep the same ID if admission is uncertain.
      if(r.status < 500 && r.status !== 429) pending=null;
      if(r.status===401){enabled=false;show(false,false);}
      if(d.error==="disabled")enabled=false;
      el("msg").textContent=text[d.error]||"叫醒沒有完成。";
    }
  } catch {el("msg").textContent="暫時無法確認結果，再按一次會沿用這次指令。";}
  finally{el("wake").disabled=!enabled;}
};
el("logout").onclick=async()=>{
  try{const r=await api("logout",{});if(!r.ok)throw new Error();pending=null;await refresh();}
  catch{el("msg").textContent="登出未確認，請重試。";}
};
refresh().catch(()=>{el("msg").textContent="目前無法連線，請重新整理。";});
