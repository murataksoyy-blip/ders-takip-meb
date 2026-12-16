"""Convert a fresh, year-checked MEB download into an offline calendar."""
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from datetime import date, timedelta
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import openpyxl
import xlrd
import holidays


def clean(value):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFC', str(value or ''))).strip()


def cell(value):
    # Preserve boundaries between distinct outcomes and between their topics.
    return '\n'.join(filter(None, map(clean, str(value or '').splitlines())))


def sheets(name, content):
    if name.endswith('.xls'):
        for sheet in xlrd.open_workbook(file_contents=content, formatting_info=True).sheets():
            rows = [sheet.row_values(i) for i in range(sheet.nrows)]
            for top, bottom, left, right in sheet.merged_cells:
                for i in range(top+1, bottom):
                    rows[i][left] = rows[top][left]
            yield sheet.name, rows
    else:
        book = openpyxl.load_workbook(BytesIO(content), data_only=True)
        for sheet in book:
            rows = [list(row) for row in sheet.iter_rows(max_col=14, max_row=min(2000, sheet.max_row), values_only=True)]
            for area in sheet.merged_cells.ranges:
                if area.min_col <= 14:
                    for i in range(area.min_row, min(area.max_row, len(rows))):
                        rows[i][area.min_col-1] = rows[area.min_row-1][area.min_col-1]
            yield sheet.title, rows


def workbooks(file):
    if file.suffix == '.xlsx':
        yield file.name, file.read_bytes()
    elif file.suffix == '.rar':
        for pattern in ['*BULUNAN*', '*BULUNMAYAN*']:
            yield pattern, subprocess.check_output(['tar', '-xOf', str(file), pattern])
    else:
        with ZipFile(file) as archive:
            for name in archive.namelist():
                if '__MACOSX' not in name and name.endswith(('.xls', '.xlsx')):
                    yield name, archive.read(name)


def read_archive(file):
    for name, content in workbooks(file):
        for title, rows in sheets(name, content):
            if title.startswith('Sayfa') and file.suffix != '.xlsx':
                continue
            yield clean(name), clean(title), [[clean(v) if i<3 else cell(v) for i,v in enumerate(r[:14])] for r in rows if any(r)]


subjects = {
    'beden-egitimi-ve-oyun': 'Beden Eğitimi ve Oyun', 'beden-egitimi-ve-spor': 'Beden Eğitimi ve Spor',
    'bilisim-teknolojileri-ve-yazilim': 'Bilişim Teknolojileri ve Yazılım',
    'biyoloji': 'Biyoloji', 'cografya': 'Coğrafya', 'felsefe': 'Felsefe', 'fen-bilimleri': 'Fen Bilimleri',
    'fizik': 'Fizik', 'gorsel-sanatlar': 'Görsel Sanatlar', 'hayat-bilgisi': 'Hayat Bilgisi',
    'ilkokul-matematik': 'Matematik', 'ortaokul-matematik': 'Matematik', 'matematik': 'Matematik',
    'ilkokul-turkce': 'Türkçe', 'ortaokul-turkce': 'Türkçe', 'ingilizce': 'İngilizce',
    'coklu-yabanci-dil-egitim-modeli-ingilizce': 'İngilizce',
    'coklu-yabanci-dil-egitim-modeli-almanca': 'Almanca',
    'insan-haklarivatandaslik-ve-demokrasi': 'İnsan Hakları, Vatandaşlık ve Demokrasi',
    'kimya': 'Kimya', 'muzik': 'Müzik', 'ortaokul-teknoloji-ve-tasarim': 'Teknoloji ve Tasarım',
    'sosyal-bilgiler': 'Sosyal Bilgiler', 'tarih': 'Tarih', 'temel-matematik': 'Temel Matematik',
    'tc-inkilap-tarihi-ve-ataturkculuk': 'T.C. İnkılap Tarihi ve Atatürkçülük',
    'turk-dili-ve-edebiyati': 'Türk Dili ve Edebiyatı',
}
religion = {
    'dkab':'Din Kültürü ve Ahlak Bilgisi', 'kuran':"Kur'an-ı Kerim",
    'peygamberimizinhayati':'Peygamberimizin Hayatı', 'temeldinibilgiler':'Temel Dini Bilgiler',
    'mesleki_arapca':'Mesleki Arapça', 'arapca':'Arapça', 'akaid':'Akaid', 'fikih':'Fıkıh',
    'hadis':'Hadis', 'siyer':'Siyer', 'tefsir':'Tefsir', 'kelam':'Kelam', 'dinlertarihi':'Dinler Tarihi',
    'islamkulturmedeniyeti':'İslam Kültür ve Medeniyeti', 'hitabet':'Hitabet ve Mesleki Uygulama',
}


def identify(file, book, sheet):
    if file.suffix == '.xlsx':
        key = file.name[9:].lower()
        subject = next(title for code, title in religion.items() if code in key)
        grade = 0 if 'hazirlik' in key else int(re.search(r'\d+', key)[0])
        variant = 'İmam hatip' if 'aihl' in key and 'kuran' in key else ''
        return subject, grade, variant
    slug = file.name.split('-dersi')[0].split('-yillik')[0]
    subject = subjects[slug]
    grade = 0 if 'HAZIRLIK' in sheet.upper() else int(re.search(r'\d+', sheet)[0])
    variant = ''
    if 'SOSYAL B' in book and grade not in range(1, 9):
        variant = 'Sosyal Bilimler Lisesi'
    elif 'FEN L' in book or 'FEN BÿL' in book:
        variant = 'Fen Lisesi'
    elif 'ANADOLU' in book:
        variant = 'Anadolu Lisesi'
    if 'SAAT' in sheet:
        variant += ' · ' + re.search(r'\d+ SAAT', sheet)[0].lower()
    if slug.startswith('coklu-'):
        variant = 'ÇYDEM'
    if file.suffix == '.rar' and grade:
        variant = 'Hazırlık sonrası' if book == '*BULUNAN*' else 'Hazırlıksız lise'
    if subject == 'Türkçe' and grade in (4, 8):
        variant = 'Ada' if 'ADA' in sheet else 'Hecce' if 'Hecce' in sheet else 'MEB'
    if subject == 'Tarih' and grade == 12:
        subject = subjects['tc-inkilap-tarihi-ve-ataturkculuk']
    if subject == 'Felsefe' and 'Sosyoloji' in book:
        subject = 'Sosyoloji'
    return subject, grade, variant


months = 'ocak şubat mart nisan mayıs haziran temmuz ağustos eylül ekim kasım aralık'.split()


def teaching_weeks(books, year):
    # A sheet votes at most once per week. Recess weeks have no numbered lessons.
    votes = Counter()
    for _, _, _, rows in books:
        seen = set()
        for row in rows:
            match = re.search(r'^\d+\.?\s*hafta\s*:?\s*(\d{1,2})\b', row[1], re.I)
            if not match:
                continue
            label = row[1].lower().replace('\u0307', '')
            month = next((months.index(m)+1 for m in re.findall('|'.join(months), label)), None)
            if month is None:
                continue
            try:
                day = date(year + (month < 9), month, int(match[1]))
            except ValueError:
                continue
            if day.weekday() == 0:
                seen.add(day)
        votes.update(seen)
    weeks = sorted(d for d, n in votes.items() if n >= len(books) * .4)
    if not (34 <= len(weeks) <= 40 and weeks[0].month == 9 and weeks[-1].month == 6
            and all((b-a).days <= 28 for a, b in zip(weeks, weeks[1:]))):
        raise ValueError(f'Haftalar tutarsız: {weeks}')
    return weeks


def period(label, mondays, closed):
    numbers = [int(s) for s in re.findall(r'\d+', label)]
    if len(numbers) < 2:
        return
    if re.search('hafta|week|woche', label, re.I):
        index = numbers.pop(0) - 1
        if not 0 <= index < len(mondays) or len(numbers) < 2:
            return
        start = mondays[index]
        if start.day != numbers[0] and 'hafta' in label.lower():
            # Some workbooks count recess weeks; prefer the explicit dates.
            start = next((d for d in mondays if d.day == numbers[0] and months[d.month-1] in label.lower()), start)
    else:
        start = next((d for d in mondays if d.day == numbers[0] and months[d.month-1] in label.lower()), None)
        if not start:
            return
    end = start + timedelta(days=4)
    while start in closed and start.day != numbers[0]:
        start += timedelta(days=1)
    while end in closed and end.day != numbers[1]:
        end -= timedelta(days=1)
    if start == date(2027, 5, 24) and numbers[1] == 26:  # explicit short week in 2026–27
        end -= timedelta(days=2)
    if start > end or numbers[:2] != [start.day, end.day]:
        return  # contradictory date and week; don't silently shift an outcome
    return start.isoformat(), end.isoformat()


def weekly_rows(rows, subject, grade, mondays, closed):
    header = [clean(v) for v in next(r for r in rows[:6] if r[1] in ('HAFTA', 'WOCHE', 'WEEK'))]
    goal_col = next((i for i in (4, 5, 6) if header[i] == 'KAZANIM' or header[i].startswith('ÖĞRENME ÇIKTI')), None)
    if goal_col is None:
        if subject != 'Türkçe' and not header[5].startswith(('LEARNING ', 'LERNERGEBNISSE')):
            raise ValueError(f'Kazanım sütunu tanınmadı: {subject} {grade}')
        goal_col = 5
    topic_col = 3 if goal_col == 4 or subject in ('İngilizce', 'Almanca') else 5 if header[5].startswith('KONU') else 4
    cols = [goal_col]
    if subject == 'Türkçe' and grade >= 4:
        cols = [5, 6, 7, 8] if grade in (4, 8) else [6, 9, 10, 11] if grade == 5 else [6, 7, 8, 9]
    groups = {}
    for row in rows:
        interval = period(row[1], mondays, closed)
        if not interval:
            continue
        goals = [row[i] for i in cols if len(row[i]) > 3]
        if not goals or not (row[topic_col] or row[3]):
            continue
        topic = row[topic_col] or row[3]
        if len(topic) > 500 and row[3]:
            topic = row[3]
        topics, outcomes, hours = groups.setdefault(interval, ([], [], []))
        if topic and topic not in topics:
            topics.append(topic)
        for goal in goals:
            if goal not in outcomes:
                outcomes.append(goal)
        if row[2] and row[2] not in hours:
            hours.append(row[2])
    for (start, end), (topics, goals, hours) in sorted(groups.items()):
        yield start, end, '\n'.join(topics), '\n'.join(goals), hours[0] if len(hours) == 1 else ''


def elective_book(file, book, sheet):
    if sheet in ('MANTIK', 'Psikoloji'):
        return ('Mantık' if sheet == 'MANTIK' else sheet, [11, 12],
                'Anadolu Lisesi' if 'ANADOLU' in book else 'Sosyal Bilimler Lisesi')
    if sheet.startswith('SBÇ '):
        return 'Sosyal Bilim Çalışmaları', [9, 10, 11, 12], 'Sosyal Bilimler Lisesi · '+sheet
    level = re.search(r'temeldinibilgiler_(ortaokul|ortao+gretim)([12])', file.name, re.I)
    if level:
        grades = [5, 6, 7, 8] if level[1].lower() == 'ortaokul' else [9, 10, 11, 12]
        return 'Seçmeli Temel Dinî Bilgiler', grades, 'İslam '+level[2]


def convert(cache):
    sources = json.loads((cache/'sources.json').read_text(encoding='utf8'))
    year = sources['year']
    books, extra = [], []
    for file in sorted((cache/name for name in sources['files']), key=lambda f: (['.zip','.rar','.xlsx'].index(f.suffix), f.name.lower())):
        for book, sheet, rows in read_archive(file):
            heading = re.search(r'(20\d\d)\s*[-–]\s*20\d\d', rows[0][0])
            if heading and int(heading[1]) != year:
                continue
            elective = elective_book(file, book, sheet)
            if elective:
                extra.append((file, *elective, rows))
            else:
                books.append((file, book, sheet, rows))
    mondays = teaching_weeks(books, year)
    closed = {d for d in holidays.TR(years=[year, year+1]) if d.weekday() < 5 and d-timedelta(days=d.weekday()) in mondays}
    plans, texts = [], {}
    for file, book, sheet, rows in books:
        subject, grade, variant = identify(file, book, sheet)
        weeks = []
        for start, end, topic, goal, hours in weekly_rows(rows, subject, grade, mondays, closed):
            if (weeks and weeks[-1]['until'] >= start) or not 0 <= grade <= 12:
                raise ValueError(f'Geçersiz plan: {subject} {grade} {start}')
            weeks.append(dict(date=start, until=end, topic=texts.setdefault(topic, len(texts)),
                              goal=texts.setdefault(goal, len(texts)), hours=hours))
        if len(weeks) < 25:
            raise ValueError(f'Eksik plan: {subject} {grade} {len(weeks)} hafta')
        plans.append(dict(subject=subject, grade=grade, variant=variant, source=file.name, weeks=weeks))
    if len(plans) != len({(p['subject'], p['grade'], p['variant']) for p in plans}):
        raise ValueError('Tekrarlanan plan')
    if len(plans) < 230 or len({p['subject'] for p in plans}) < 39 or sum(len(p['weeks']) for p in plans) < 7800:
        raise ValueError('Ders veya hafta eksik')
    print(len(plans), 'plans', len({p['subject'] for p in plans}), 'subjects', sum(len(p['weeks']) for p in plans), 'weeks')
    # A numbered week may be reserved for school events. Count only sheets
    # with actual learning outcomes, as in the offline elective timetable.
    coverage = Counter()
    for plan in plans:
        days = [date.fromisoformat(w['date']) for w in plan['weeks']]
        coverage.update({d-timedelta(days=d.weekday()) for d in days})
    calendar = [dict(date=d.isoformat(), until=(d+timedelta(days=4)).isoformat())
                for d in mondays if coverage[d] >= len(plans)*.4]
    base = dict(year=f'{year} – {year+1}', holidays=sorted(d.isoformat() for d in closed),
                plans=plans, texts=list(texts), teachingWeeks=calendar)
    if len(extra) < 11:
        raise ValueError('Seçmeli ders çalışma kitapları eksik')
    plans, texts = [], {}
    for file, subject, grades, variant, rows in extra:
        weeks = [dict(date=start, until=end, topic=texts.setdefault(topic, len(texts)),
                      goal=texts.setdefault(goal, len(texts)), hours=hours)
                 for start, end, topic, goal, hours in weekly_rows(rows, subject, grades[0], mondays, closed)]
        if len(weeks) < 25 or any(a['until'] >= b['date'] for a, b in zip(weeks, weeks[1:])):
            raise ValueError(f'Eksik seçmeli planı: {subject} {variant}')
        plans.append(dict(subject=subject, grades=grades, variant=variant, source=file.name, weeks=weeks))
    for name, data in [('framework', base), ('electivePlans', dict(plans=plans, texts=list(texts)))]:
        (cache/f'{name}.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf8')
    subprocess.run(['node', str(Path(__file__).with_name('electives.mjs')), str(cache)], check=True)
    return json.loads((cache/'complete.json').read_text(encoding='utf8'))


def publish(package, folder):
    folder.mkdir(parents=True, exist_ok=True)
    index = folder/'index.json'
    year = int(package['year'][:4])
    items = json.loads(index.read_text(encoding='utf8'))['years'] if index.exists() else []
    if items:
        last = items[-1]
        if year not in (last['year'], last['year']+1):
            raise ValueError('Beklenmeyen eğitim yılı')
        prior = json.loads((folder/last['file']).read_text(encoding='utf8'))
        def courses(data):
            return {(p['subject'], p['grade']) for p in data['plans']}
        missing = courses(prior)-courses(package)
        if missing:
            raise ValueError(f'Eksik dersler: {missing}')
        if 'electiveGoals' in prior:
            def modules(data):
                return Counter((g['subject'], g['grade'], g.get('level')) for g in data['electiveGoals'])
            lost = modules(prior) - modules(package)
            if lost:
                raise ValueError(f'Eksilen seçmeli kazanımları kontrol edin: {lost}')
    raw = json.dumps(package, ensure_ascii=False, separators=(',', ':')).encode()
    digest = hashlib.sha256(raw).hexdigest()
    name = f'{year}-{digest[:16]}.json'
    (folder/name).write_bytes(raw)
    items = [item for item in items if item['year'] != year]
    items.append(dict(year=year, file=name, sha256=digest, electives=True))
    index.write_bytes(json.dumps(dict(years=items), indent=2).encode())


if __name__ == '__main__':
    cache, folder = map(Path, sys.argv[1:3])
    package = convert(cache)
    publish(package, folder)
    (folder/f"secmeli-{package['year'][:4]}.md").write_bytes((cache/'electives.md').read_bytes())
