import json

with open('d:\\HyperBots\\submission.json') as f:
    data = json.load(f)

dc = [f for f in data['findings'] if f['category'] == 'date_cascade']
print(f'Date cascade: {len(dc)}')
for f in dc[:5]: 
    print(f.get('document_refs'), f.get('description'))

pe = [f for f in data['findings'] if f['category'] == 'price_escalation']
print(f'Price escalation: {len(pe)}')

wtr = [f for f in data['findings'] if f['category'] == 'wrong_tax_rate']
print(f'Wrong tax rate: {len(wtr)}')
for f in wtr: 
    print(f.get('document_refs'), f.get('description'))

dp = [f for f in data['findings'] if f['category'] == 'double_payment']
print(f'Double payment: {len(dp)}')
for f in dp: 
    print(f.get('document_refs'), f.get('description'))

qa = [f for f in data['findings'] if f['category'] == 'quantity_accumulation']
print(f'Quantity accumulation: {len(qa)}')
for f in qa[:5]: 
    print(f.get('document_refs'), f.get('description'))
