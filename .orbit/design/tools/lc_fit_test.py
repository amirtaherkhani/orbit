import os as _os; ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))+'/'  # .orbit/design/
# Check for lc_fit's height limit: a board over 8000px stops the step, is named, and nothing is written.
# Run: sh .orbit/design/tools/py .orbit/design/tools/lc_fit_test.py
import json,os,shutil,subprocess,sys,tempfile
F='FitTest.dc.html'
def run(content):
    with tempfile.TemporaryDirectory() as d:
        os.symlink(ROOT+'../../public',d+'/public'); d+='/.orbit/design'; shutil.copytree(ROOT+'tools',d+'/tools'); os.mkdir(d+'/project')  # lc_fit reads Grafana's fonts
        s=open(ROOT+'project/RefComponents2.dc.html').read()
        a=s.index('<div class="pg"'); b=s.index('</div>\n</x-dc>')
        open(d+'/project/'+F,'w').write(s[:a]+f'<div class="pg" style="min-height:9000px"><div style="height:{content}px">Test</div>'+s[b:])
        json.dump({'boards':{F:{'title':'R99 · Test','w':1440,'h':900,'x':0,'y':0}}},open(d+'/project/canvas.json','w'))
        r=subprocess.run([sys.executable,d+'/tools/lc_fit.py'],capture_output=True,text=True)
        return r,json.load(open(d+'/project/canvas.json'))['boards'][F]['h']
r,h=run(8100); assert r.returncode and 'R99 · Test' in r.stderr and h==900,(r,h)
r,h=run(7000); assert r.returncode==0 and 7000<h<=8000,(r,h)   # the 9000px min-height is a default, not content
print('lc_fit limit ok')
