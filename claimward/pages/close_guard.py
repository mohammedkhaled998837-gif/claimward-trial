"""Warn before closing a tab with unsaved form entry.

Only POST forms are guarded: a GET search loses nothing. The guard
snapshots every field at load and warns on beforeunload only while
a value differs from its snapshot, so an untouched form, or one
restored to its entered values, closes silently; submitting stands
the guard down.
"""

CLOSE_GUARD = """<script data-close-guard>
(function(){
var submitting=false;
function valueOf(el){
if(el.type==='checkbox'||el.type==='radio'){return el.checked?'1':'0';}
if(el.type==='file'){return el.files.length?el.files[0].name+':'+el.files[0].size:'';}
return el.value;
}
var forms=[].slice.call(document.querySelectorAll("form[method='post']"));
forms.forEach(function(form){
form.dataset.snapshot=[].slice.call(
form.querySelectorAll('input,select,textarea')).map(valueOf).join('\\u0001');
form.addEventListener('submit',function(){submitting=true;});
});
function dirty(){
return forms.some(function(form){
return [].slice.call(form.querySelectorAll('input,select,textarea'))
.map(valueOf).join('\\u0001')!==form.dataset.snapshot;
});
}
window.addEventListener('beforeunload',function(event){
if(!submitting&&dirty()){event.preventDefault();event.returnValue='';}
});
})();
</script>"""
