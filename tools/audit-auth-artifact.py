"""Audit decompressed AAB/APK payloads for removed embedded QA authentication."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

MARKERS = (
    'QaAuthenticationRepository', 'qaLoginAvailable', 'returnToLoginForQa',
    'onQaReturnToLogin', 'qa@example.com', 'clutch-qa', 'qa-session:',
    'QA 검증용 로그인', 'QA 전용 인증 체험', 'QA 전용 가입 체험',
    'QA 검증용 계정', 'QA 로그인 화면으로',
    '실제 계정 인증이 아닌 화면 검증용입니다.',
)


def audit(path, expected_origin=None):
    hits = []
    server_auth = False
    origin_present = False
    with ZipFile(path) as archive:
        names = archive.namelist()
        dex = [name for name in names if name.endswith('.dex')]
        if not dex:
            raise ValueError('Artifact contains no DEX payload')
        for name in names:
            payload = archive.read(name)
            if name.endswith('.dex') and expected_origin and expected_origin.encode('utf-8') in payload:
                origin_present = True
            if name.endswith('.dex') and b'HttpAuthenticationRepository;' in payload:
                server_auth = True
            for marker in MARKERS:
                if any(marker.encode(encoding) in payload for encoding in ('utf-8', 'utf-16-le', 'utf-16-be')):
                    hits.append({'entry': name, 'marker': marker})
    return dict(artifact=str(path.resolve()), sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                entries_checked=len(names), dex_files=len(dex),
                server_auth_present=server_auth, expected_origin=expected_origin,
                expected_origin_present=origin_present if expected_origin else None, forbidden_matches=hits,
                passed=not hits and server_auth and (not expected_origin or origin_present))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('artifact', type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--expected-origin')
    args = parser.parse_args()
    result = audit(args.artifact, args.expected_origin)
    output = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        args.out.write_text(output + '\n', encoding='utf-8')
    print(output)
    raise SystemExit(0 if result['passed'] else 1)
