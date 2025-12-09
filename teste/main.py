
import re
import csv
from pathlib import Path


def load_text(path):
	return Path(path).read_text(encoding="utf-8", errors="ignore")


def validate_email(email):
	# Strict-ish validation: no consecutive dots, valid tld (2+ letters)
	if '..' in email:
		return False
	pattern = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
	return bool(pattern.match(email))


def find_emails(text):
	# finds candidates
	pattern = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
	return [(m.group(0), m.start(), m.end()) for m in pattern.finditer(text)]


def find_phones(text):
	# capture phones with optional country and area
	phone_re = re.compile(r"(\+\d{1,3}[ \-]?)?(?:\(?\d{2}\)?[ \-]?)?\d{4,5}[ \-]?\d{4}")
	return [(m.group(0), m.start(), m.end()) for m in phone_re.finditer(text)]


def fix_email_common_typos(email):
	if not email or '@' not in email:
		return email
	email = email.strip()
	# split local and domain
	local, domain = email.rsplit('@', 1)
	# remove consecutive dots in local part
	local = re.sub(r"\.\.+", ".", local)
	domain = domain.lower()
	# common misspellings mapping
	fixes = {
		'gmil.com': 'gmail.com',
		'gamil.com': 'gmail.com',
		'hotmal.com': 'hotmail.com',
		'gmail..com': 'gmail.com',
		'gmail.com.br.': 'gmail.com.br',
		'uol.com.br.': 'uol.com.br',
	}
	# remove consecutive dots in domain
	domain = re.sub(r"\.\.+", ".", domain)
	# strip stray punctuation
	domain = domain.strip(' .;:,')
	domain = fixes.get(domain, domain)
	corrected = f"{local}@{domain}"
	return corrected


def extract_name_near(text, pos):
	# search backwards for a capitalized name or 'NOME:' label
	window = text[max(0, pos - 160):pos]
	# try labeled form
	m = re.search(r"NOME:\s*([A-ZÀ-Ý][A-Za-zÀ-ÿ\'\-]+(?:\s+[A-ZÀ-Ý][A-Za-zÀ-ÿ\'\-]+){0,3})", window)
	if m:
		return m.group(1).strip().title()
	# otherwise search for last sequence of 2-4 capitalized words
	m2 = re.findall(r"([A-ZÀ-Ý][A-Za-zÀ-ÿ\'\-]+(?:\s+[A-ZÀ-Ý][A-Za-zÀ-ÿ\'\-]+){1,3})", window)
	if m2:
		return m2[-1].strip().title()
	return ''


def normalize_phone(raw):
	s = raw.strip()
	# preserve original + if present to detect explicit country
	has_plus = '+' in s
	digits = re.sub(r"\D", "", s)

	cc = ''
	if has_plus:
		# try to extract country code from raw
		m = re.match(r"\+?(\d{1,3})", re.sub(r"\s+", "", s))
		if m:
			cc = m.group(1)
			# remove leading country digits if they match
			if digits.startswith(cc):
				digits = digits[len(cc):]
	elif digits.startswith('55') and len(digits) > 11:
		cc = '55'
		digits = digits[2:]

	if not cc:
		# default country code when absent
		cc = '55'

	# now digits should be area+subscriber in many cases
	area = ''
	subscriber = digits
	if len(digits) >= 10:
		area = digits[:2]
		subscriber = digits[2:]
	elif len(digits) in (8,9):
		# no area in captured digits
		area = ''
		subscriber = digits

	# formatting
	if cc == '55':
		if area:
			if len(subscriber) == 9:
				# mobile: 9 + 8 digits -> show as 9 XXXX-XXXX
				return f"+55 ({area}) {subscriber[0]} {subscriber[1:5]}-{subscriber[5:]}"
			elif len(subscriber) == 8:
				return f"+55 ({area}) {subscriber[0:4]}-{subscriber[4:]}"
			else:
				# fallback grouping
				if len(subscriber) > 4:
					return f"+55 ({area}) {subscriber[:-4]}-{subscriber[-4:]}"
				return f"+55 ({area}) {subscriber}"
		else:
			# no area
			if len(subscriber) == 9:
				return f"+55 {subscriber[0]} {subscriber[1:5]}-{subscriber[5:]}"
			if len(subscriber) == 8:
				return f"+55 {subscriber[0:4]}-{subscriber[4:]}"
			return f"+55 {subscriber}"
	else:
		# other country codes: keep cc and format similarly
		if area:
			if len(subscriber) > 4:
				return f"+{cc} ({area}) {subscriber[:-4]}-{subscriber[-4:]}"
			return f"+{cc} ({area}) {subscriber}"
		else:
			if len(subscriber) > 4:
				return f"+{cc} {subscriber[:-4]}-{subscriber[-4:]}"
			return f"+{cc} {subscriber}"


def pair_records(text):
	emails = find_emails(text)
	phones = find_phones(text)
	phones_used = set()

	records = []

	# iterate emails in order and try to find nearest phone after the email
	for email, e_start, e_end in emails:
		# attempt to fix common typos first
		email_corrected = fix_email_common_typos(email)
		email_valid = validate_email(email_corrected)
		# find phone whose start is after email and within 180 chars, else closest
		candidate = None
		for i, (p_raw, p_start, p_end) in enumerate(phones):
			if i in phones_used:
				continue
			# prefer phone after email
			if p_start >= e_end and p_start - e_end <= 180:
				candidate = (i, p_raw, p_start, p_end)
				break
		if candidate is None:
			# pick nearest unused phone
			nearest = None
			best_dist = None
			for i, (p_raw, p_start, p_end) in enumerate(phones):
				if i in phones_used:
					continue
				dist = abs(p_start - e_end)
				if best_dist is None or dist < best_dist:
					best_dist = dist
					nearest = (i, p_raw, p_start, p_end)
			candidate = nearest

		phone_raw = candidate[1] if candidate else ''
		phone_idx = candidate[0] if candidate else None
		if phone_idx is not None:
			phones_used.add(phone_idx)

		# try to extract name near email start
		name = extract_name_near(text, e_start)
		records.append({
			'name': name,
			'email': email_corrected,
			'email_valid': email_valid,
			'phone_raw': phone_raw,
		})

	return records


def write_csv(records, out_path):
	p = Path(out_path)
	with p.open('w', newline='', encoding='utf-8') as f:
		writer = csv.writer(f)
		writer.writerow(['Nome', 'Email', 'Telefone'])
		for r in records:
			phone_norm = normalize_phone(r['phone_raw']) if r['phone_raw'] else ''
			# keep email as-is (validation info available in logs)
			writer.writerow([r['name'], r['email'], phone_norm])


def write_separate_files(records, base_path):
	base = Path(base_path)
	nomes = base / 'nomes.txt'
	emails = base / 'emails.txt'
	telefones = base / 'telefones.txt'

	with nomes.open('w', encoding='utf-8') as fn, \
		 emails.open('w', encoding='utf-8') as fe, \
		 telefones.open('w', encoding='utf-8') as ft:
		for r in records:
			name = r['name'] or ''
			email = r['email'] or ''
			phone = normalize_phone(r['phone_raw']) if r['phone_raw'] else ''
			fn.write(name + '\n')
			fe.write(email + '\n')
			ft.write(phone + '\n')



def main():
	base = Path(__file__).parent
	src = base / 'dados-Jassy.txt'
	if not src.exists():
		print('Arquivo `dados-Jassy.txt` não encontrado no diretório do script.')
		return

	txt = load_text(src)
	records = pair_records(txt)

	out = base / 'saida_tratada.csv'
	write_csv(records, out)
	# arquivos separados
	write_separate_files(records, base)
	# criar uma cópia com o nome mais explícito de tabela
	tabela = base / 'tabela_tratada.csv'
	write_csv(records, tabela)

	# summary
	total = len(records)
	valid_emails = sum(1 for r in records if r['email_valid'])
	print(f'Total registros extraídos: {total}')
	print(f'Emails válidos: {valid_emails}')
	print(f'CSV gerado em: {out}')
	print(f'Arquivos separados gerados: nomes.txt, emails.txt, telefones.txt')
	print(f'Tabela gerada em: {tabela}')


if __name__ == '__main__':
	main()
