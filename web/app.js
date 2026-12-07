const tg=window.Telegram?.WebApp; tg?.ready(); tg?.expand();
const headers={"Content-Type":"application/json","X-Telegram-Init-Data":tg?.initData||""};
const demo = location.hostname==="localhost" || location.hostname==="127.0.0.1";
async function api(path,method="GET",body){const h={...headers};if(demo)h["X-Demo-Mode"]="true";const r=await fetch("/api"+path,{method,headers:h,body:body?JSON.stringify(body):undefined});const d=await r.json();if(!r.ok)throw Error(d.detail||"Ошибка");return d}
function toast(s){const el=document.getElementById("result");el.textContent=s;el.classList.remove("hidden")}
async function refresh(){try{const d=await api("/me");document.getElementById("coins").textContent=d.coins.toLocaleString("ru-RU");document.getElementById("items").innerHTML=d.inventory.length?d.inventory.map(x=>`<div class="item"><div>🎁 ${x.gift}<small>${x.rarity}</small></div><button onclick="upgrade(${x.id})">Upgrade</button></div>`).join(""):"<p style='color:#aaa'>Коллекция пока пуста. Открой первый кейс!</p>"}catch(e){toast("Открой приложение через Telegram-бота после настройки.")}}
async function openCase(){try{const d=await api("/case","POST",{});toast(`🎉 Выпал предмет: ${d.gift} · ${d.rarity}`);refresh()}catch(e){toast(e.message)}}
async function daily(){try{await api("/daily","POST",{});toast("🎁 Получено 250 демо-монет!");refresh()}catch(e){toast(e.message)}}
async function upgrade(id){try{const d=await api("/upgrade","POST",{gift_id:id});toast(d.message);refresh()}catch(e){toast(e.message)}}
function showInventory(){document.querySelector('[data-tab="inventory"]').click()}
document.querySelectorAll("nav button").forEach(b=>b.onclick=()=>{document.querySelectorAll("nav button").forEach(x=>x.classList.remove("active"));b.classList.add("active");document.querySelectorAll("main.panel").forEach(x=>x.classList.add("hidden"));document.getElementById(b.dataset.tab).classList.remove("hidden");if(b.dataset.tab==="rating")loadLeaders()});
async function loadLeaders(){try{const a=await api("/leaderboard");document.getElementById("leaders").innerHTML=a.map((x,i)=>`<div class="item"><div>${i+1}. ${x.username||"Игрок"}</div><b>${x.coins} ◆</b></div>`).join("")}catch(e){}}
refresh();
