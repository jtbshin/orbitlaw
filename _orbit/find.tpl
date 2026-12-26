<style>
#finder{border:0;padding-bottom:8px}#finder label{font-size:15px;font-weight:600;color:#623021}
#finder div{display:flex;border-bottom:2px solid #64291f;gap:12px}
#finder input{border:0;background:transparent;min-width:0;width:100%;font:inherit;color:#361412;padding:12px 0}
#finder button,.tag{border:0;cursor:pointer;white-space:nowrap;background:none;color:#704134;padding:6px 0;font-size:14px}
#found{font-size:14px;margin-top:12px;color:#654d40}
.story small{font-size:13px;color:#795734}.story{border-top:1px solid #e1d4c3;padding:15px 0}
.story .excerpt{display:block;color:#595451;font-size:14px;line-height:1.75;margin-top:4px}
.story a{font-weight:600;padding:3px 0}.story a span{font-weight:400}
.story .inside,.group .go{font-weight:500;font-size:14px;text-decoration:underline;text-underline-offset:4px;margin-top:6px}
.tag{padding:4px 9px;margin:5px 6px 0 0;font-size:13px;background:#f1e9dc;border-radius:5px;white-space:normal}
.tag:hover,.tag:focus-visible{color:white;background:#62251d}
[hidden]{display:none!important}
</style>
<section id="finder" hidden><label for="find">제목 · 본문 미리보기 · 태그 검색</label><div><input id="find" type="search" placeholder="형사공탁, 차용증, 퇴직금 등" autocomplete="off" maxlength="70"><button id="reset" type="button">전체 보기</button></div><p id="found" aria-live="polite"></p></section>
<script>
document.addEventListener("DOMContentLoaded",()=>{
 const q=document.getElementById('find'), groups=[...document.querySelectorAll('.group')], norm=t=>t.replace(/[\s#·]+/g,'').toLowerCase();
 function filter(){
 let hit=new Set(),key=norm(q.value);
 for(const g of groups){
 let active=false;
 for(const a of g.querySelectorAll('.story')){
 const ok=norm(a.textContent).includes(key);
 a.hidden=!ok;
 if(ok){active=true;hit.add(a.querySelector('a').href)}
 }
 g.hidden=!active;
 }
 document.getElementById('found').textContent=hit.size?(key?'검색 결과 ':'전체 ')+hit.size+'건':'일치하는 글이 없습니다. 검색어를 줄여 보세요.';
 }
 q.oninput=filter;
 document.getElementById('reset').onclick=()=>{q.value='';filter();q.focus()};
 document.querySelectorAll('.tag').forEach(b=>b.onclick=()=>{q.value=b.dataset.tag;filter();document.getElementById('finder').scrollIntoView()});
 document.getElementById('finder').hidden=false;filter();
});
</script>
