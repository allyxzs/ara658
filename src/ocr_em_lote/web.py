"""Página do scanner de mesa (tudo inline, sem CDN, sem rede externa)."""

PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 658 · OCR em Lote</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#d8d2c2;color:#2b2b26;font-family:Georgia,'Times New Roman',serif}
header{padding:22px 34px 4px}
h1{margin:0;font-size:32px;letter-spacing:.5px}
.sub{color:#5c574c;margin:4px 0 0}
.aviso{margin:14px 34px 0;background:#fff8e1;border:2px dashed #b33a2b;
 padding:10px 14px;border-radius:6px;font-size:15px}
main{display:flex;gap:26px;padding:24px 34px 36px;flex-wrap:wrap;align-items:flex-start}
/* ---- o scanner de mesa ---- */
.mesa{flex:1 1 520px;max-width:680px}
.tampa{height:74px;margin:0 26px;background:linear-gradient(180deg,#6b7276,#454b4e);
 border-radius:14px 14px 4px 4px;transform:perspective(500px) rotateX(38deg);
 transform-origin:bottom;box-shadow:0 -6px 18px rgba(0,0,0,.25) inset;
 display:flex;align-items:flex-start;justify-content:center;padding-top:10px;
 color:#cfd6d2;font-size:13px;letter-spacing:3px}
.corpo{background:#565d60;border-radius:18px;padding:22px 22px 16px;
 box-shadow:0 18px 34px rgba(43,43,38,.35)}
.vidro{position:relative;background:#fdfcf6;border:6px solid #33383b;
 border-radius:4px;min-height:340px;padding:26px 30px;overflow:hidden}
.vidro::after{content:"";position:absolute;inset:0;
 background:linear-gradient(115deg,rgba(255,255,255,.35) 0%,transparent 42%);
 pointer-events:none}
.faixa-luz{position:absolute;left:0;right:0;height:26px;top:-30px;
 background:linear-gradient(180deg,transparent,rgba(127,212,193,.85),transparent);
 animation:varrer 4.5s ease-in-out infinite alternate}
@keyframes varrer{from{top:2%}to{top:92%}}
.pagina{font-size:19px;line-height:1.85;white-space:pre-wrap}
.pagina .incerta{background:#f6c9c0;outline:2px solid #b33a2b;border-radius:3px;
 padding:0 2px;cursor:help}
.pagina .media{background:#f9e3b8;outline:2px solid #d97b29;border-radius:3px;
 padding:0 2px;cursor:help}
.frente{display:flex;justify-content:space-between;align-items:center;
 padding:12px 6px 2px;color:#cfd6d2;font-size:13px;letter-spacing:2px}
.led{width:12px;height:12px;border-radius:50%;background:#7fd4c1;
 box-shadow:0 0 10px #7fd4c1;display:inline-block;margin-right:8px}
/* ---- painel lateral ---- */
.painel{flex:1 1 330px;max-width:460px;background:#f4f0e4;border:2px solid #8a8474;
 border-radius:10px;padding:18px 20px;box-shadow:6px 6px 0 #8a8474}
.painel h2{margin:0 0 10px;font-size:20px}
label{display:block;font-size:14px;margin:12px 0 4px;color:#5c574c}
select,input,textarea{width:100%;padding:8px;border:1.5px solid #8a8474;
 border-radius:5px;background:#fffdf4;font-family:inherit;font-size:15px}
textarea{min-height:130px;font-family:ui-monospace,Menlo,monospace;font-size:12.5px}
button{margin-top:16px;width:100%;padding:12px;border:0;border-radius:8px;
 background:#2e6f5e;color:#fdfcf6;font-family:inherit;font-size:17px;cursor:pointer}
button:hover{background:#25594c}
.erro{color:#b33a2b;min-height:20px;margin-top:10px}
.resumo{font-size:16px;margin:14px 0 6px}
.hist{margin:8px 0}
.hist .linha{display:flex;align-items:center;gap:8px;font-size:13px;margin:3px 0}
.hist .rot{width:52px;text-align:right}
.hist .barra{height:16px;border-radius:2px;min-width:2px}
.fila{list-style:none;padding:0;margin:8px 0;font-size:14.5px}
.fila li{border-bottom:1px dotted #8a8474;padding:6px 0}
.fila b{color:#b33a2b}
.ctx{color:#5c574c;font-size:13px}
</style></head><body>
<header><h1>ARA 658 · OCR em Lote</h1>
<p class="sub">documentos escaneados virando texto em massa — família ARA 6xx</p></header>
<p class="aviso"><strong>Honestidade:</strong> este agente <strong>não faz OCR</strong>
e não lê imagens. Ele organiza as <em>saídas</em> de um OCR que você já rodou
(ex.: Tesseract) — texto puro, hOCR e TSV com confiança por palavra.</p>
<main>
<section class="mesa" aria-label="Scanner de mesa">
 <div class="tampa">TAMPA ABERTA</div>
 <div class="corpo">
  <div class="vidro"><div class="faixa-luz"></div>
   <div class="pagina" id="pagina">Cole uma saída de OCR no painel ao lado
e aperte “Analisar no scanner”. As palavras incertas
aparecem destacadas aqui no vidro.</div>
  </div>
  <div class="frente"><span><span class="led"></span>PRONTO</span>
  <span>127.0.0.1:6580 · local</span></div>
 </div>
</section>
<aside class="painel">
 <h2>Painel do lote</h2>
 <label for="formato">Formato da saída colada</label>
 <select id="formato"><option value="tsv">TSV (Tesseract)</option>
 <option value="hocr">hOCR</option><option value="texto">Texto puro</option></select>
 <label for="limiar">Limiar de revisão (confiança abaixo de)</label>
 <input id="limiar" type="number" min="0" max="100" value="80">
 <label for="busca">Buscar termo no lote (opcional)</label>
 <input id="busca" type="text" placeholder="ex.: arquivo">
 <label for="conteudo">Saída do OCR (cole aqui)</label>
 <textarea id="conteudo" placeholder="cole o TSV, o hOCR ou o texto…"></textarea>
 <button id="analisar" type="button">Analisar no scanner</button>
 <p class="erro" id="erro" role="alert"></p>
 <p class="resumo" id="resumo"></p>
 <div class="hist" id="hist"></div>
 <h2>Fila de revisão</h2>
 <ul class="fila" id="fila"><li class="ctx">nada por aqui ainda</li></ul>
 <h2 id="busca-titulo" hidden>Busca</h2>
 <ul class="fila" id="busca-lista"></ul>
</aside>
</main>
<script>
const CORES={"<50":"#b33a2b","50-70":"#d97b29","70-85":"#c9a227","85-95":"#5d8a4a",">=95":"#2e6f5e"};
const $=id=>document.getElementById(id);
function esc(s){return String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
async function analisar(){
 $("erro").textContent="";
 const corpo={formato:$("formato").value,conteudo:$("conteudo").value,
   limiar:Number($("limiar").value),busca:$("busca").value.trim()};
 let r;
 try{r=await fetch("/api/analisar",{method:"POST",
   headers:{"Content-Type":"application/json"},body:JSON.stringify(corpo)});}
 catch(e){$("erro").textContent="sem resposta do servidor local";return;}
 const dados=await r.json();
 if(!r.ok){$("erro").textContent=dados.erro||"erro ao analisar";return;}
 const lote=dados.lote;
 $("resumo").textContent=lote.palavras+" palavras · confiança média "+
   (lote.confianca_media===null?"— (sem confiança)":lote.confianca_media+"%")+
   " · "+lote.abaixo_do_limiar+" abaixo do limiar"+
   (lote.pct_abaixo_do_limiar===null?"":" ("+lote.pct_abaixo_do_limiar+"%)");
 const maior=Math.max(1,...Object.values(lote.histograma));
 $("hist").innerHTML=Object.entries(lote.histograma).map(([faixa,n])=>
   '<div class="linha"><span class="rot">'+esc(faixa)+'</span>'+
   '<span class="barra" style="background:'+CORES[faixa]+';width:'+
   Math.round(220*n/maior)+'px"></span><span>'+n+'</span></div>').join("");
 // página no vidro: contextos da fila marcam as palavras incertas
 const incertas=new Map(dados.fila_revisao.map(i=>[i.palavra,i.confianca]));
 const linhas=[...new Set(dados.fila_revisao.map(i=>i.contexto))];
 $("pagina").innerHTML=(linhas.length?linhas:["nenhuma palavra abaixo do limiar — página limpa!"])
   .map(l=>esc(l).split(" ").map(p=>{
     const limpa=p.replace(/[.,;:!?()]/g,"");
     if(incertas.has(limpa)){const c=incertas.get(limpa);
       return '<span class="'+(c<50?"incerta":"media")+'" title="confiança '+c+'%">'+p+"</span>";}
     return p;}).join(" ")).join("\n");
 $("fila").innerHTML=dados.fila_revisao.length?dados.fila_revisao.map(i=>
   "<li><b>"+esc(i.palavra)+"</b> · "+i.confianca+"% · pág. "+i.pagina+
   " linha "+i.linha+'<br><span class="ctx">'+esc(i.contexto)+"</span></li>").join("")
   :'<li class="ctx">nenhum trecho incerto</li>';
 if(dados.busca){
   $("busca-titulo").hidden=false;
   $("busca-lista").innerHTML=dados.busca.ocorrencias.length?
     dados.busca.ocorrencias.map(o=>"<li><b>"+esc(o.palavra)+"</b> · "+
       (o.confianca===null?"sem confiança":o.confianca+"%")+
       '<br><span class="ctx">'+esc(o.contexto)+"</span></li>").join("")
     :'<li class="ctx">nenhuma ocorrência</li>';
 } else {$("busca-titulo").hidden=true;$("busca-lista").innerHTML="";}
}
$("analisar").addEventListener("click",analisar);
</script></body></html>
"""
