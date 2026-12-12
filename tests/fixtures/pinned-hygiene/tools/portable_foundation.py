#!/usr/bin/env python3
"""Offline declaration checks for proposed portable foundation contracts.

This is not an owner resolver, artifact downloader, adoption engine or publisher.
Output is deliberately text-free so private input cannot enter public diagnostics.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
from urllib.parse import unquote, urlsplit

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / 'fixtures/portable-foundation'
SCHEMAS = ('organization-consumer', 'foundation-distribution', 'organization-resolved-state')
LIMIT = 2 * 1024 * 1024


class ContractError(ValueError):
    """Never include rejected values or private paths in an exception."""


def require(condition, code='PF-SHAPE'):
    if not condition:
        raise ContractError(code)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'PF-DUPLICATE-KEY')
        result[key] = value
    return result


def load(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        meta = os.fstat(stream.fileno())
        require(stat.S_ISREG(meta.st_mode) and 0 < meta.st_size <= LIMIT, 'PF-INPUT')
        raw = stream.read(LIMIT + 1)
    require(len(raw) <= LIMIT, 'PF-INPUT')
    return json.loads(raw, object_pairs_hook=unique, parse_constant=lambda _: require(False))


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode('utf-8')


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def binding(value):
    return {key: value[key] for key in ('id', 'version')} | {'sha256': digest(value)}


def timestamp(value):
    require(isinstance(value, str) and value.endswith('Z'), 'PF-CLOCK')
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except (ValueError, TypeError):
        raise ContractError('PF-CLOCK') from None
    require(parsed.tzinfo is not None, 'PF-CLOCK')
    return parsed


def artifacts(value):
    if isinstance(value, dict):
        if {'uri', 'revision', 'sha256', 'visibility', 'type'} <= value.keys():
            yield value
        for item in value.values():
            yield from artifacts(item)
    elif isinstance(value, list):
        for item in value:
            yield from artifacts(item)


def validate_artifact(item):
    uri = item['uri']
    if uri.startswith('urn:sha256:'):
        require(uri == 'urn:sha256:' + item['sha256'], 'PF-ARTIFACT-BINDING')
        return
    require(not any(ord(c) < 33 or ord(c) == 127 for c in uri) and '\\' not in uri, 'PF-URI')
    parsed = urlsplit(uri)
    require(parsed.scheme == 'https' and parsed.hostname and parsed.username is None
            and parsed.password is None and not parsed.query and not parsed.fragment, 'PF-URI')
    require('@' not in unquote(parsed.netloc), 'PF-URI')
    parts = unquote(parsed.path).split('/')
    require(not any(part in ('.', '..', 'main', 'master', 'HEAD', 'develop', 'trunk') for part in parts), 'PF-MUTABLE-REF')


def index(items, key='id'):
    result = {item[key]: item for item in items}
    require(len(result) == len(items), 'PF-DUPLICATE-ID')
    return result


def validate(profile, distribution, state, *, as_of, public_output=False):
    """Check cross-document declarations only; do not infer native conformance."""
    clock = timestamp(as_of)
    for name, value in zip(SCHEMAS, (profile, distribution, state)):
        schema = load(ROOT / 'schemas' / f'{name}.v1alpha1.schema.json')
        require(Draft202012Validator(schema, format_checker=FormatChecker()).is_valid(value))
    for item in artifacts([profile, distribution, state]):
        validate_artifact(item)
        require(not public_output or item['visibility'] == 'public', 'PF-PRIVATE-PROJECTION')
    require(not public_output or profile['privacy']['visibility'] == 'public', 'PF-PRIVATE-PROJECTION')
    require(profile['privacy']['visibility'] == 'public' or profile['privacy']['publication'] == 'deny', 'PF-PRIVATE-PUBLICATION')
    if profile['provider']:
        require(profile['provider']['kind'] == profile['kind'], 'PF-PROVIDER-KIND')
        require(profile['control_repository']['name'].split('/')[0].lower() == profile['provider']['login'].lower(), 'PF-CONTROL-OWNER')
    require(profile['distribution'] == binding(distribution), 'PF-DISTRIBUTION-BINDING')
    require(state['profile'] == binding(profile) and state['distribution'] == binding(distribution), 'PF-STALE-STATE')
    caps, selected = index(distribution['capabilities']), index(profile['capabilities'])
    require(selected.keys() <= caps.keys(), 'PF-UNKNOWN-CAPABILITY')
    require(set(profile['capability_defaults']) <= caps.keys()
            and set(profile['capability_defaults']) <= selected.keys(), 'PF-UNKNOWN-DEFAULT')
    enabled = {key for key, value in selected.items() if value['selection'] != 'disabled'}
    require(all(not cap['required'] or key in enabled for key, cap in caps.items()), 'PF-REQUIRED-EXCLUSION')
    required = {key for key, cap in caps.items() if cap['required']} | {
        key for key, choice in selected.items() if choice['selection'] == 'required'}
    active = set().union(*[(required | set(profile['capability_defaults']) | set(item['include'])) - set(item['exclude'])
                          for item in profile['repository_selections']])
    diagnostics = set()
    policies = set()
    for policy in profile['policy_selections']:
        key = policy['capability_id']
        require(key in enabled and policy['contract'] in caps[key]['contracts']
                and policy['artifact'] == caps[key]['artifact'], 'PF-UNSUPPORTED-POLICY')
        identity = (key, policy['contract']['id'], policy['contract']['version'])
        require(identity not in policies, 'PF-DUPLICATE-POLICY')
        policies.add(identity)
    for key, choice in selected.items():
        cap = caps[key]
        require(choice['profile'] is None or choice['profile'] in cap['profiles'], 'PF-UNKNOWN-PROFILE')
        overrides = index(choice['overrides'], 'key')
        supported = index(cap['supported_overrides'], 'key')
        require(overrides.keys() <= supported.keys(), 'PF-UNSUPPORTED-OVERRIDE')
        for name, override in overrides.items():
            require(any(type(override['value']) is type(value) and override['value'] == value
                        for value in supported[name]['allowed_values']), 'PF-UNSUPPORTED-OVERRIDE')
    for key, cap in caps.items():
        require(len({(x['id'], x['version']) for x in cap['contracts']}) == len(cap['contracts']), 'PF-DUPLICATE-CONTRACT')
        require(not cap['replacement'] or cap['replacement'] in caps and cap['replacement'] != key, 'PF-REPLACEMENT')
        require(not any(value == 'verified' for value in cap['assurance'].values()) or cap['assurance_evidence'], 'PF-ASSURANCE-EVIDENCE')
        if distribution['lifecycle'] == 'released':
            require(cap['artifact']['type'] != 'source-contract', 'PF-SOURCE-RELEASE')
        for dep in cap['requires']:
            target = caps.get(dep['capability_id'])
            require(target is not None and dep['contract'] in target['contracts'], 'PF-INCOMPATIBLE-CONTRACT')
        if key in active:
            if cap['availability'] != 'available':
                diagnostics.add('PF-' + cap['availability'].upper())
            if cap['lifecycle'] != 'supported':
                diagnostics.add('PF-' + cap['lifecycle'].upper())
    exceptions = index(profile['exceptions'])
    for exception in exceptions.values():
        require(exception['capability_id'] in caps, 'PF-EXCEPTION-SCOPE')
        review, expiry = timestamp(exception['review_at']), timestamp(exception['expires_at'])
        require(review < expiry, 'PF-EXCEPTION-CLOCK')
        require(exception['status'] == 'proposed' or exception['approval'] is not None, 'PF-EXCEPTION-APPROVAL')
        if exception['status'] != 'approved' or expiry <= clock or review > clock or exception['compatibility'] == 'blocked':
            diagnostics.add('PF-EXCEPTION-BLOCKED')
    repos = state['repositories']
    names = [repo['repository']['name'].lower() for repo in repos]
    require(len(set(names)) == len(names), 'PF-DUPLICATE-REPOSITORY')
    intentions = {item['repository']['name'].lower(): item for item in profile['repository_selections']}
    require(len(intentions) == len(profile['repository_selections']), 'PF-DUPLICATE-REPOSITORY')
    require(set(names) == intentions.keys(), 'PF-REPOSITORY-BINDING')
    for repo in repos:
        if profile['provider']:
            require(repo['repository']['name'].split('/')[0].lower() == profile['provider']['login'].lower(), 'PF-CONSUMER-STATE')
        actual = index(repo['capabilities'])
        intent = intentions[repo['repository']['name'].lower()]
        include, exclude = set(intent['include']), set(intent['exclude'])
        require(include <= enabled and exclude <= enabled and not include & exclude, 'PF-REPOSITORY-SELECTION')
        require(not required & exclude, 'PF-REQUIRED-EXCLUSION')
        expected = (required | set(profile['capability_defaults']) | include) - exclude
        require(expected <= enabled and actual.keys() == expected, 'PF-STATE-CAPABILITIES')
        for key in expected:
            require(all(dep['capability_id'] in expected for dep in caps[key]['requires']), 'PF-INCOMPATIBLE-CONTRACT')
        require(set(repo['exceptions']) <= exceptions.keys(), 'PF-UNKNOWN-EXCEPTION')
        native_ids = index(repo['native_state'], 'capability_id')
        require(native_ids.keys() <= expected, 'PF-NATIVE-OWNER')
        for key, native in native_ids.items():
            require(native['producer'] == caps[key]['producer'] and native['consumer_id'] == profile['id']
                    and native['repository'] == repo['repository'] and native['profile_sha256'] == digest(profile)
                    and native['distribution_sha256'] == digest(distribution)
                    and native['artifact_sha256'] == caps[key]['artifact']['sha256'], 'PF-NATIVE-SUBJECT')
        for key, adoption in actual.items():
            require(adoption['artifact_sha256'] == caps[key]['artifact']['sha256'], 'PF-ARTIFACT-BINDING')
            if adoption['status'] == 'adopted':
                require(adoption['evidence'] and key in native_ids and repo['ownership'], 'PF-NATIVE-EVIDENCE')
            if adoption['status'] != 'adopted':
                diagnostics.add('PF-NATIVE-QUALIFICATION-PENDING')
            if adoption['status'] == 'excepted':
                require(any(exceptions[e]['capability_id'] == key for e in repo['exceptions']), 'PF-EXCEPTION-SCOPE')
    if not repos:
        diagnostics.add('PF-NATIVE-QUALIFICATION-PENDING')
    if state['rollback'] is not None:
        previous = state['rollback']
        require(previous['profile']['id'] == profile['id'] and previous['distribution']['id'] == distribution['id'], 'PF-ROLLBACK-IDENTITY')
        require(previous['profile'] != binding(profile) or previous['distribution'] != binding(distribution), 'PF-ROLLBACK-NOOP')
    if distribution['lifecycle'] == 'source-preview':
        diagnostics.add('PF-SOURCE-PREVIEW')
    # Even fully consistent declarations cannot authenticate claims or grant execution.
    return {'schema_version':'egohygiene.portable-foundation-check/v1alpha1',
            'valid':True, 'readiness':'gated' if diagnostics else 'declared-compatible',
            'diagnostics':sorted(diagnostics), 'authority':'declarations-only',
            'artifact_integrity':'not-verified', 'native_conformance':'not-verified',
            'adoption_authorized':False, 'publication_authorized':False}


def validate_fixtures():
    distribution = load(FIXTURES / 'distribution.synthetic.json')
    for name in ('external', 'personal', 'egohygiene'):
        p = load(FIXTURES / f'consumer.{name}.json')
        s = load(FIXTURES / f'state.{name}.json')
        validate(p, distribution, s, as_of='2026-12-06T00:00:00Z', public_output=True)
    for name, expected in load(FIXTURES / 'artifact-bindings.json').items():
        require(Path(name).name == name, 'PF-INPUT')
        require(hashlib.sha256((FIXTURES / name).read_bytes()).hexdigest() == expected, 'PF-ARTIFACT-BINDING')
    p = load(FIXTURES / 'consumer.egohygiene-source.json')
    d = load(FIXTURES / 'distribution.egohygiene-source.json')
    s = load(FIXTURES / 'state.egohygiene-source.json')
    result = validate(p, d, s, as_of='2026-12-06T00:00:00Z', public_output=True)
    require(result['readiness'] == 'gated' and 'PF-SOURCE-PREVIEW' in result['diagnostics'])
    return {'valid':True, 'consumers':3, 'real_consumer_candidates':1,
            'fixture_artifact_integrity':'verified', 'authority':'fixture-and-declaration-checks-only'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('validate', 'export', 'validate-export', 'validate-fixtures'))
    parser.add_argument('--profile'); parser.add_argument('--distribution'); parser.add_argument('--state')
    parser.add_argument('--bundle'); parser.add_argument('--output'); parser.add_argument('--as-of')
    parser.add_argument('--public-output', action='store_true')
    parser.add_argument('--require-released', action='store_true')
    args = parser.parse_args(argv)
    try:
        if args.command == 'validate-fixtures':
            result = validate_fixtures()
        else:
            require(args.as_of is not None, 'PF-CLOCK')
            if args.command == 'validate-export':
                require(args.bundle is not None, 'PF-INPUT')
                packet = load(args.bundle)
                require(set(packet) == {'schema_version','profile','distribution','state'} and packet['schema_version'] == 'egohygiene.portable-foundation-export/v1alpha1')
                p, d, s = (packet[key] for key in ('profile','distribution','state'))
            else:
                require(all((args.profile, args.distribution, args.state)), 'PF-INPUT')
                p, d, s = map(load, (args.profile, args.distribution, args.state))
            result = validate(p, d, s, as_of=args.as_of, public_output=args.public_output)
            require(not args.require_released or d['lifecycle'] == 'released' and result['readiness'] == 'declared-compatible', 'PF-RELEASE-GATE')
            if args.command == 'export':
                require(args.output is not None, 'PF-OUTPUT')
                packet = {'schema_version':'egohygiene.portable-foundation-export/v1alpha1','profile':p,'distribution':d,'state':s}
                raw = canonical(packet) + b'\n'
                require(len(raw) <= LIMIT, 'PF-INPUT')
                fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                with os.fdopen(fd, 'wb') as stream:
                    stream.write(raw)
        print(json.dumps(result, sort_keys=True))
        return 0
    except ContractError as error:
        print(json.dumps({'valid':False, 'diagnostics':[str(error)], 'authority':'declarations-only'}))
        return 2
    except (ValueError, TypeError, KeyError, OSError, RecursionError):
        print(json.dumps({'valid':False, 'diagnostics':['PF-INVALID-OR-UNAVAILABLE'], 'authority':'declarations-only'}))
        return 2


if __name__ == '__main__':
    sys.exit(main())
