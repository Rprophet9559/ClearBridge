"""Rebuild submission PDFs and editable UML. Requires reportlab (documentation only)."""
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, ElementTree
from xml.sax.saxutils import escape
import math
import re
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Preformatted, Table, TableStyle, KeepTogether

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs';OUT.mkdir(exist_ok=True)
INK='#17384F';BLUE='#EAF2F8';GREEN='#E8F4EE';GRAY='#536C7D'
doc=Element('mxfile',host='app.diagrams.net',version='29.0.0')
c=canvas.Canvas(str(OUT/'Final_UML.pdf'))
c.setTitle('ClearBridge Final UML');c.setAuthor('ClearBridge project')
W,H=1200,900
root=None;counter=0

def new_page(name,subtitle,height=900):
    global H,root,counter
    H=height;counter=0;c.setPageSize((W,H))
    d=SubElement(doc,'diagram',name=name,id=name.replace(' ','-').lower())
    m=SubElement(d,'mxGraphModel',grid='1',gridSize='10',page='1',pageScale='1',pageWidth=str(W),pageHeight=str(H))
    root=SubElement(m,'root');SubElement(root,'mxCell',id='0');SubElement(root,'mxCell',id='1',parent='0')
    text(40,32,'ClearBridge | '+name,26,bold=True)
    text(40,70,subtitle,13)
    text(40,H-26,'Version 1.0  |  Browser + local Python service  |  Published requirements FR-1 to FR-7 and NFR-1 to NFR-7',10)

def cell(value,style,vertex=True):
    global counter
    counter+=1
    return SubElement(root,'mxCell',id='n'+str(counter),value=value,style=style,parent='1',**({'vertex':'1'} if vertex else {'edge':'1'}))

def text(x,y,value,size=12,bold=False,color=INK):
    c.setFillColor(colors.HexColor(color));c.setFont('Helvetica-Bold' if bold else 'Helvetica',size)
    for i,line in enumerate(value.split('\n')):c.drawString(x,H-y-size-i*size*1.3,line)
    el=cell(value,f'text;html=0;whiteSpace=wrap;align=left;verticalAlign=top;fontSize={size};fontStyle={1 if bold else 0};fontColor={color};strokeColor=none;fillColor=none;')
    SubElement(el,'mxGeometry',x=str(x),y=str(y),width=str(max(10,max(len(s) for s in value.split('\n'))*size*.58)),height=str(len(value.split('\n'))*size*1.3+5),**{'as':'geometry'})

def box(x,y,w,h,value,ellipse=False,fill=BLUE,size=13,align='center',top=False):
    c.setStrokeColor(colors.HexColor(INK));c.setFillColor(colors.HexColor(fill));c.setLineWidth(1)
    if ellipse:c.ellipse(x,H-y-h,x+w,H-y,fill=1)
    else:c.roundRect(x,H-y-h,w,h,6,fill=1)
    lines=value.split('\n');start=y+12 if top else y+h/2-len(lines)*size*1.3/2
    c.setFillColor(colors.HexColor(INK));c.setFont('Helvetica',size)
    for i,line in enumerate(lines):
        if align=='left':c.drawString(x+12,H-start-size-i*size*1.3,line)
        else:c.drawCentredString(x+w/2,H-start-size-i*size*1.3,line)
    el=cell(value,f'html=0;whiteSpace=wrap;{("ellipse;" if ellipse else "rounded=1;")}fontSize={size};fontColor={INK};strokeColor={INK};fillColor={fill};align={align};verticalAlign={"top" if top else "middle"};spacing=12;')
    SubElement(el,'mxGeometry',x=str(x),y=str(y),width=str(w),height=str(h),**{'as':'geometry'})

def edge(points,label='',dashed=False,arrow='open',labelpos=None):
    c.setStrokeColor(colors.HexColor(INK));c.setFillColor(colors.HexColor(INK));c.setLineWidth(1)
    c.setDash(5,4) if dashed else c.setDash()
    for (x,y),(xx,yy) in zip(points,points[1:]):c.line(x,H-y,xx,H-yy)
    c.setDash()
    if arrow!='none':
        (x,y),(xx,yy)=points[-2:];theta=math.atan2(yy-y,xx-x)
        a=(xx-10*math.cos(theta-.45),yy-10*math.sin(theta-.45));b=(xx-10*math.cos(theta+.45),yy-10*math.sin(theta+.45))
        c.line(xx,H-yy,a[0],H-a[1]);c.line(xx,H-yy,b[0],H-b[1])
        if arrow=='triangle':c.line(a[0],H-a[1],b[0],H-b[1])
    el=cell('',f'html=0;endArrow={"block" if arrow=="triangle" else arrow};endFill=0;strokeColor={INK};dashed={1 if dashed else 0};',False)
    g=SubElement(el,'mxGeometry',relative='1',**{'as':'geometry'})
    for name,p in [('sourcePoint',points[0]),('targetPoint',points[-1])]:SubElement(g,'mxPoint',x=str(p[0]),y=str(p[1]),**{'as':name})
    if len(points)>2:
        ar=SubElement(g,'Array',**{'as':'points'})
        for p in points[1:-1]:SubElement(ar,'mxPoint',x=str(p[0]),y=str(p[1]))
    if label:
        x,y=labelpos or ((points[0][0]+points[-1][0])/2,(points[0][1]+points[-1][1])/2-20)
        width=c.stringWidth(label,'Helvetica',11)
        c.setFillColor(colors.white);c.rect(x-3,H-y-15,width+6,17,fill=1,stroke=0)
        text(x,y,label,11)

def actor(x,y,label):
    c.setStrokeColor(colors.HexColor(INK));c.circle(x,H-y,13,fill=0);c.line(x,H-y-13,x,H-y-58)
    c.line(x-25,H-y-30,x+25,H-y-30);c.line(x,H-y-58,x-22,H-y-87);c.line(x,H-y-58,x+22,H-y-87)
    text(x-35,y+95,label,12)
    el=cell('',f'shape=umlActor;html=0;fontSize=12;strokeColor={INK};fillColor=#FFFFFF;')
    SubElement(el,'mxGeometry',x=str(x-30),y=str(y-15),width='60',height='110',**{'as':'geometry'})

def frame(x,y,w,h,label):
    c.setStrokeColor(colors.HexColor('#8EA5B5'));c.setLineWidth(1);c.rect(x,H-y-h,w,h,fill=0)
    el=cell('', 'html=0;fillColor=none;strokeColor=#8EA5B5;')
    SubElement(el,'mxGeometry',x=str(x),y=str(y),width=str(w),height=str(h),**{'as':'geometry'})
    text(x+8,y+6,label,12,True)

new_page('Use Case Diagram','User goals and external collaborators. System boundary includes the browser and local service.')
frame(210,110,780,665,'ClearBridge')
actor(75,350,'User');actor(1090,155,'Speech provider');actor(1090,350,'OpenAI API');actor(1090,565,'Windows target')
cases=[('Enter or edit request',255,155),('Record speech',255,270),('Review proposed action',255,385),('Approve or cancel',255,500),('Set practice / voice options',255,615),('View activity history',255,700),('Transcribe speech',705,270),('Interpret one request',705,385),('Validate action',705,480),('Run approved live action',705,585),('Simulate practice approval',705,690)]
for label,x,y in cases:box(x,y,230,55,label,True,size=12)
for y in [182,297,412,527,642,727]:edge([(105,395),(165,395),(165,y),(255,y)],arrow='none')
edge([(485,297),(705,297)],'<<include>>',True,labelpos=(555,275))
edge([(485,412),(705,412)],'<<include>>',True,labelpos=(555,390))
edge([(820,440),(820,480)],'<<include>>',True,labelpos=(830,451))
edge([(705,612),(605,612),(605,535),(485,535)],'<<extend>> [live]',True,labelpos=(495,568))
edge([(705,717),(565,717),(565,550),(475,550)],'<<extend>> [practice]',True,labelpos=(490,665))
edge([(1060,200),(1015,200),(1015,297),(935,297)],arrow='none')
edge([(1060,395),(935,412)],arrow='none')
edge([(1060,610),(935,612)],arrow='none')
box(210,795,940,55,'Every live action requires a valid preview and explicit approval. Practice mode never sends desktop input.\nOptional Google gTTS supplies fixed spoken status feedback; it does not interpret requests.',fill='#FFF5DB',size=12)
c.showPage()

new_page('Sequence Diagram','Single-request lifecycle, including cancellation, validation, practice and guarded live execution.',1120)
xs=[90,285,505,735,945,1110];labels=['User','Browser UI','Local Service','Interpreter / LLM','Windows target','SQLite']
for x,label in zip(xs,labels):box(x-65,110,130,50,label,size=12);edge([(x,160),(x,1020)],dashed=True,arrow='none')
def msg(a,b,y,label,dashed=False):edge([(xs[a],y),(xs[b],y)],label,dashed,labelpos=((xs[a]+xs[b])/2-c.stringWidth(label,'Helvetica',11)/2,y-19))
msg(0,1,205,'Type or record; edit transcript')
msg(1,2,255,'Submit text + UUID + session token')
box(425,275,230,55,'Check origin, token, input\nCreate interpreting state',size=12)
msg(2,3,360,'Interpret one request (30 s deadline)')
msg(3,2,405,'Structured proposal / rejection',True)
box(425,425,230,55,'Validate action; capture target\nSet pending; expire in 120 s',size=12)
msg(2,1,515,'Plain-language preview',True)
frame(25,550,1140,160,'opt [edit / cancel / expire]')
msg(1,2,590,'Cancel request ID (or expiry check)')
msg(2,5,630,'Record metadata-only terminal outcome')
msg(2,1,675,'Disable approval; no execution',True)
frame(25,740,1140,270,'opt [pending + explicit approval + matching text digest]')
msg(1,2,780,'Approve UUID + current text')
box(415,802,370,42,'[practice on] Record simulated approval; no input',fill=GREEN,size=12)
msg(2,4,885,'[live] 5 s countdown; recheck target / focus; execute once')
msg(4,2,925,'Completed / failed / cancelled',True)
msg(2,5,965,'Save outcome; clear transient action')
msg(2,1,1000,'Text result; optional fixed voice feedback',True)
text(40,1040,'Late interpretation results cannot revive cancelled requests. Cancellation during execution cannot undo input already delivered.',12)
c.showPage()

new_page('Class Diagram','Project classes, module functions and dependencies. Dashed arrows indicate use; solid associations retain state.')
def cls(x,y,w,h,title,attributes,methods):
    box(x,y,w,h,'',fill=BLUE)
    text(x+12,y+10,title,16,True)
    edge([(x,y+40),(x+w,y+40)],arrow='none')
    text(x+12,y+52,'\n'.join(attributes),12)
    split=y+62+len(attributes)*16
    edge([(x,split),(x+w,split)],arrow='none')
    text(x+12,split+10,'\n'.join(methods),12)
cls(40,135,300,220,'Interpreter',['demo: bool','key: str [environment only]','model: str'],['interpret(text)','_request(text)','offline(text) {static}'])
cls(435,135,330,290,'Service',['requests: dict[UUID, RequestState]','practice: bool','lock: RLock; ttl: 120 s','countdown: 5 s'],['submit(id, text); approve(id, text)','cancel(id); state(id); settings(values)','_run(...); _expire(...); _finish(...)','close()'])
cls(865,135,290,220,'Store',['path: str -> voicesafe.db'],['record(id, kind, outcome)','history(); preferences()','save_preferences(values)','connect() [closes connection]'])
cls(40,545,330,255,'RequestState',['request_id: str; digest: str','status: str; created: monotonic time','action: Action | None','target: tuple | None','cancelled: threading.Event'],['Dataclass; in-memory only'])
cls(435,545,330,210,'Action',['kind: str','value: object'],['description(): str','wire(): dict','Frozen dataclass'])
cls(865,545,290,255,'DesktopTarget',['process: Popen | None','title: unique str'],['open(); snapshot(require_focus=False)','execute(action, expected, cancelled)','close()'])
edge([(435,230),(340,230)],'uses',True,labelpos=(365,210))
edge([(765,230),(865,230)],'uses',True,labelpos=(793,210))
edge([(480,425),(480,475),(205,475),(205,545)],'owns 0..1000',labelpos=(235,451))
edge([(720,425),(720,480),(1005,480),(1005,545)],'uses',True,labelpos=(830,456))
edge([(370,655),(435,655)],'0..1',labelpos=(388,635))
edge([(600,425),(600,545)],'validates',True,labelpos=(610,503))
box(40,825,1115,40,'main.make_handler() creates HTTP Handler; actions.validate() enforces bounds. Browser JavaScript owns UI state; backend owns approval.',fill='#FFF5DB',size=12)
c.showPage();c.save()
ElementTree(doc).write(OUT/'Final_UML.drawio',encoding='utf-8',xml_declaration=True)

styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='CodeLine',fontName='Courier',fontSize=8,leading=11,spaceAfter=4))
styles['BodyText'].fontSize=10;styles['BodyText'].leading=14;styles['BodyText'].spaceAfter=7
styles['Heading1'].fontSize=22;styles['Heading1'].textColor=colors.HexColor(INK)
styles['Heading2'].fontSize=15;styles['Heading2'].spaceBefore=14

def inline(s):
    s=escape(s)
    s=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',s)
    s=re.sub(r'`([^`]+)`',r'<font name="Courier">\1</font>',s)
    return s

def markdown_pdf(source,dest):
    flow=[];code=False;table=[]
    def flush():
        nonlocal table
        if not table:return
        width=504/len(table[0]);cells=[[Paragraph(inline(v),ParagraphStyle('cell',parent=styles['BodyText'],fontSize=8,leading=11,spaceAfter=0)) for v in row] for row in table]
        t=Table(cells,colWidths=[width]*len(table[0]),repeatRows=1,hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor(BLUE)),('VALIGN',(0,0),(-1,-1),'TOP'),('GRID',(0,0),(-1,-1),.4,colors.HexColor('#B9CCD8')),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
        flow.extend([t,Spacer(1,10)]);table=[]
    for line in source.read_text(encoding='utf-8-sig').splitlines():
        s=line.strip()
        if s.startswith('```'):flush();code=not code;continue
        if code:
            # Paragraph wrapping keeps long PowerShell commands inside the page.
            flow.append(Paragraph(escape(line),styles['CodeLine']));continue
        if s.startswith('|'):
            if re.fullmatch(r'[| :\-]+',s):continue
            table.append([v.strip() for v in s.strip('|').split('|')]);continue
        flush()
        if not s:continue
        if s.startswith('# '):flow.append(Paragraph(inline(s[2:]),styles['Heading1']))
        elif s.startswith('## '):flow.append(Paragraph(inline(s[3:]),styles['Heading2']))
        elif s.startswith('### '):flow.append(Paragraph(inline(s[4:]),styles['Heading3']))
        else:flow.append(Paragraph(inline(s),styles['BodyText']))
    flush()
    def footer(canvas,document):
        canvas.setFont('Helvetica',9);canvas.setFillColor(colors.HexColor(GRAY));canvas.drawString(54,30,'ClearBridge | Version 1.0');canvas.drawRightString(558,30,str(document.page))
    SimpleDocTemplate(str(dest),pagesize=(612,792),rightMargin=54,leftMargin=54,topMargin=45,bottomMargin=50,title=dest.stem.replace('_',' ')).build(flow,onFirstPage=footer,onLaterPages=footer)

markdown_pdf(ROOT/'README.md',OUT/'Run_Guide.pdf')
markdown_pdf(OUT/'Acceptance.md',OUT/'Acceptance_Report.pdf')
print('Built Final_UML.pdf, Final_UML.drawio, Run_Guide.pdf, Acceptance_Report.pdf')
