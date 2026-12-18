"""Refresh uploaded textbooks from Git's file list while retaining curated metadata."""
import hashlib,json,re,subprocess
from pathlib import Path
from urllib.parse import quote,unquote,urlsplit
from split_books import group_split_books
from validate import validate
from textbook_covers import attach_covers

TITLE_OVERRIDES = {
 'Maths/958367741-Mathematics-Applications-ATAR-Course-Revision-Series-Units-1-and-2-Revised-Edition - Copy.pdf': ('ATAR Mathematics Applications · Units 1 and 2 · Revision Series', [11]),
 'Maths/YEAR 8.pdf': ('Year 8 Mathematics', [8]),
 'Maths/YEAR 9 ESSENTIAL.pdf': ('Essential Mathematics Core · Year 9', [9]),
 'Maths/WA_Apps1and2_book.pdf': ('WA Mathematics Applications · Units 1 and 2', [11]),
 'Maths/year 10 cambridge gold.pdf': ('Cambridge Maths Gold · Year 10', [10]),
}

def build(root):
 root=Path(root);path=root/'site/catalog.json';catalog=json.loads(path.read_text());books=[part for book in catalog['books']
        for part in (book['relatedResources'] if book.get('partIds') else [book])]
 tree=subprocess.check_output(['git','ls-tree','-r','-l','-z','HEAD'],cwd=root).decode();files={}
 for row in tree.split('\0'):
  if not row:continue
  meta,name=row.split('\t',1);mode,kind,sha,size=meta.split()
  if kind=='blob' and Path(name).suffix.lower() in {'.pdf','.epub'} and not name.startswith(('site/','scripts/','.')):files[name]=(sha,int(size))
 known=set();hashes=set()
 for b in books:
  name=b.get('sourcePath')
  if not name and '/main/' in b.get('url',''):name=unquote(urlsplit(b['url']).path.split('/main/',1)[1])
  if name in files:known.add(name);hashes.add(files[name][0])
 added=[];duplicates=[]
 for name,(sha,size) in sorted(files.items()):
  if name in known or size==0:continue
  if sha in hashes:duplicates.append(name);continue
  p=Path(name);parts=p.parts;subject=next((x for x in parts if x in ['Physics','Chemistry','Biology','Human Biology','Science','Mathematics','HASS','English']),'Other')
  years=[int(y) for y in re.findall(r'Year[ _-]*(\d{1,2})',name,re.I) if 1<=int(y)<=12]
  title=re.sub(r'^\d{13}[_ -]*','',p.stem);title=re.sub(r'[_]+',' ',title);title=re.sub(r'\s+(?:EBOOK|ISBN|integration|COMPLETE|compressed).*$', '',title,flags=re.I).strip()
  if p.name=='A.B.8.pdf':title='Pearson Science 8 - Activity Book';years=[8]
  if p.name=='Pearson 7 Science.pdf':title='Pearson Science 7';years=[7]
  try:date=subprocess.check_output(['git','log','-1','--format=%aI','--',name],cwd=root,text=True).strip()[:10]
  except subprocess.CalledProcessError:date=''
  b=dict(id='book-'+hashlib.sha256(name.encode()).hexdigest()[:16],title=title or p.stem,author='Not specified',subject=subject,subjectGroup='Science' if subject in ['Science','Physics','Chemistry','Biology','Human Biology'] else 'Mathematics' if subject=='Mathematics' else 'Humanities' if subject=='HASS' else subject,years=sorted(set(years)),format=p.suffix[1:].upper(),added=date,url='https://raw.githubusercontent.com/science-vault/textbook-library/main/'+quote(name),sourcePath=name)
  books.append(b);hashes.add(sha);added.append(name)
 for book in books:
  source_path=book.get('sourcePath', '')
  if source_path.startswith('Maths/') and book['subject']=='Other':
   book['subject']=book['subjectGroup']='Mathematics'
  if source_path in TITLE_OVERRIDES:
   book['title'],book['years']=TITLE_OVERRIDES[source_path]
 validate({**catalog, 'books': books})
 catalog['books']=group_split_books(books, path.parent)
 attach_covers(catalog['books'], path.parent)
 path.write_text(json.dumps(catalog,indent=2,ensure_ascii=False)+'\n');print(f'{len(catalog["books"])} textbooks; {len(added)} newly indexed; {len(duplicates)} duplicate uploads already covered')
 return added
if __name__=='__main__':build(Path(__file__).resolve().parents[1])
