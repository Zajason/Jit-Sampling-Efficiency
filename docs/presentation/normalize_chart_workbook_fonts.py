"""Match a retained chart workbook to the deck font without changing its data.

Artifact Tool carries a source chart's workbook font through export. The current
project deck has a Geneva workbook behind an Arial chart. This targeted repair
changes only font-name XML; all sheet/formula payloads remain byte-identical.
"""
import io
import json
from pathlib import Path
import sys
import zipfile
import xml.etree.ElementTree as ET


def normalize(pptx):
    pptx = Path(pptx)
    changed = []
    output = io.BytesIO()
    with zipfile.ZipFile(pptx) as source, zipfile.ZipFile(output, 'w') as destination:
        for entry in source.infolist():
            data = source.read(entry.filename)
            if entry.filename.endswith('.xlsx'):
                workbook = io.BytesIO()
                with zipfile.ZipFile(io.BytesIO(data)) as original, zipfile.ZipFile(workbook, 'w') as revised:
                    for part in original.infolist():
                        payload = original.read(part.filename)
                        if part.filename == 'xl/styles.xml':
                            # Inspect first; exact replacement avoids reserializing namespaces.
                            root = ET.fromstring(payload)
                            names = [e for e in root.iter() if e.tag.endswith('}name') and e.get('val') == 'Geneva']
                            if names:
                                payload = payload.replace(b'val="Geneva"', b'val="Arial"')
                                changed.append({'workbook': entry.filename, 'font_records': len(names), 'from': 'Geneva', 'to': 'Arial'})
                        revised.writestr(part, payload)
                candidate = workbook.getvalue()
                with zipfile.ZipFile(io.BytesIO(data)) as a, zipfile.ZipFile(io.BytesIO(candidate)) as b:
                    for name in a.namelist():
                        if name != 'xl/styles.xml':
                            assert a.read(name) == b.read(name), name
                data = candidate
            destination.writestr(entry, data)
    pptx.write_bytes(output.getvalue())
    pptx.with_suffix('.font-normalization.json').write_text(json.dumps(changed, indent=2) + '\n')


if __name__ == '__main__':
    normalize(sys.argv[1])
