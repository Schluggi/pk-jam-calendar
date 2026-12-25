from datetime import datetime, timedelta
from sys import argv, exit

from icalendar import Calendar, Event, vCalAddress, vText
from jinja2 import Environment, FileSystemLoader
from requests import get

if len(argv) != 4:
    exit('main.py <output> <prodid> <url>')

output = argv[1]
prodid = argv[2]
url = argv[3]

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/94.0.4606.81 Safari/537.36'
}

req = get(url, headers=HEADERS)

if not req.ok:
    exit(f'Error: Got HTTP status code {req.status_code}')

data = req.json()

calendars = {}

data['categories'].append({'name': 'all'})

for category in data['categories']:
    cal = Calendar()
    cal.add('prodid', prodid)
    cal.add('version', '2.0')

    calendars[category['name']] = cal

for event_data in data['events']:
    print(event_data)
    event = Event()

    event.add('uid', event_data['id'])
    event.add('summary', event_data['title'].title())
    event.add('description', event_data['desc'])

    if event_data['all_day'] == 1:
        start = datetime.strptime(event_data['start'], '%Y-%m-%d').date()
        end = datetime.strptime(event_data['end'], '%Y-%m-%d').date()
    else:
        start = datetime.strptime(event_data['start'], '%Y-%m-%dT%H:%M')
        end = datetime.strptime(event_data['end'], '%Y-%m-%dT%H:%M')

    if event_data['start'] != event_data['end']:
        end += timedelta(days=1)

    event.add('dtstart', start)
    event.add('dtend', end)

    organizer = vCalAddress(f'MAILTO:{event_data["organizer"]["email"]}')
    organizer.params['cn'] = vText(event_data['organizer']['name'])
    organizer.params['phone'] = vText(event_data['organizer']['phone'])
    organizer.params['website'] = vText(event_data['organizer']['website'])
    event['organizer'] = organizer

    event['location'] = vText(event_data['venue']['address'])

    venue = event_data['venue']
    try:
        lat, lon = float(venue.get('lat')), float(venue.get('long'))
    except (TypeError, ValueError, OverflowError):
        pass  # GEO is optional when the venue has no usable coordinates.
    else:
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            event.add('geo', (lat, lon))

    for cat in event_data['categories']:
        calendars[cat['name']].add_component(event)

    calendars['all'].add_component(event)

cals = []
for calendar in calendars:
    filename = f'{calendar.replace(" ", "_").lower()}.ics'
    cals.append({
        'name': calendar,
        'filename': filename
    })

    with open(f'{output}/{filename}', 'wb') as f:
        print(f'saving calendar {calendar}')
        f.write(calendars[calendar].to_ical())

cals.sort(key=lambda x: x['name'])
env = Environment(loader=FileSystemLoader('templates/'))
template = env.get_template("README.md")

with open(f'{output}/README.md', 'w', encoding='utf-8') as f:
    f.write(template.render(cals=[c for c in cals if c['name'] != 'all']))
