'''Unsigned, source-conditional semantic proof for BOSLA A107.

Activity: act-mcq-07-equal-ke-momentum-relation
Surface: hints/1
Task: COMPLETE_SCIENTIFIC_MEANING
Signed predecessor: 106/429

This module verifies immutable artifact bytes and constructs a mathematical
proof. Source excerpts must be supplied from the original instructor PDF.
Matching excerpts against supplied extracted text does not authenticate
that extraction. Independent original-PDF scientific review is mandatory.

No filesystem access, subprocesses, shell, network, APIs or Codex.
'''

from __future__ import annotations

import hashlib
import unicodedata
from fractions import Fraction
from typing import Mapping


TASK_ID = '5796075f65c675c72da3a70703a4a093e341ff6ca1128c3026b68d8748018351'
BASE_HEAD = '3e3fe69a912409ab0fe6bd62725e5d309f90283e'
SOURCE_SHA256 = 'cdbea066436ace273b94aedc2eb1b22f94d0fd5b0b3f810d6bfc27469a5e7b50'
CANDIDATE_SHA256 = '454715ec1a3e23ce19099d4f1ed56babb1de3c8561473b9072c6e01ffbae9c38'
SURFACE_SHA256 = 'bd0fffe7397bf9c794d53b56a5d19f8496c600ba44e93da91d7346bdb4bd5078'
ACTIVITY = 'act-mcq-07-equal-ke-momentum-relation'
SURFACE = 'hints/1'

FROZEN_FIELD = {
    'en': 'Consider rewriting kinetic energy in terms of momentum: kinetic energy equals the square of momentum divided by twice the mass. If kinetic energy is kept fixed while mass increases, what must happen to momentum?',
    'ms': 'Pertimbangkan untuk menulis semula tenaga kinetik dalam sebutan momentum: tenaga kinetik bersamaan dengan kuasa dua momentum dibahagikan dengan dua kali jisim. Jika tenaga kinetik dikekalkan tetap manakala jisim bertambah, apakah yang mesti berlaku kepada momentum?',
    'zh': '尝试用动量来表示动能：动能等于动量的平方除以两倍的质量。如果动能保持不变而质量增加，动量必然会如何变化？',
}

SEMANTIC_SLOTS = {
    'en': {
        'kinetic_energy': 'kinetic energy',
        'momentum': 'momentum',
        'square': 'square of momentum',
        'denominator': 'twice the mass',
        'fixed_energy': 'kept fixed',
        'increasing_mass': 'mass increases',
    },
    'ms': {
        'kinetic_energy': 'tenaga kinetik',
        'momentum': 'momentum',
        'square': 'kuasa dua momentum',
        'denominator': 'dua kali jisim',
        'fixed_energy': 'dikekalkan tetap',
        'increasing_mass': 'jisim bertambah',
    },
    'zh': {
        'kinetic_energy': '动能',
        'momentum': '动量',
        'square': '动量的平方',
        'denominator': '两倍的质量',
        'fixed_energy': '保持不变',
        'increasing_mass': '质量增加',
    },
}

CORRECT_ANSWERS = {
    'en': 'At fixed positive kinetic energy, the magnitude of momentum increases in proportion to the square root of mass.',
    'ms': 'Pada tenaga kinetik positif yang tetap, magnitud momentum bertambah berkadar dengan punca kuasa dua jisim.',
    'zh': '当正的动能保持不变时，动量的大小随质量的平方根成正比增大。',
}


def _check_digest(name: str, payload: bytes, expected: str) -> None:
    if not isinstance(payload, bytes):
        raise TypeError(name + ' must be bytes')
    actual = hashlib.sha256(payload).hexdigest()
    if actual != expected:
        raise ValueError(name + ' SHA-256 mismatch')


def _compact(expression: str) -> str:
    normalized = unicodedata.normalize('NFKC', expression).casefold()
    return ''.join(
        character for character in normalized
        if not character.isspace() and character not in '*·'
    )


def check_source_witness(
    section_text: str,
    momentum_anchor: str,
    kinetic_anchor: str,
) -> None:
    '''Check conditional textual support, not PDF-extraction provenance.

    The two anchors must be verbatim spans of supplied Section 9.1 text.
    Conservative equation recognition deliberately fails closed when a
    formula cannot be established. An independent reviewer must inspect
    the original PDF and decide whether the extracted spans are genuine.
    '''
    values = (section_text, momentum_anchor, kinetic_anchor)
    if not all(isinstance(value, str) and value.strip() for value in values):
        raise ValueError('Nonempty source text and two anchors are required')

    if momentum_anchor not in section_text:
        raise ValueError('Momentum anchor is absent from supplied source text')
    if kinetic_anchor not in section_text:
        raise ValueError('Kinetic-energy anchor is absent from supplied source text')

    momentum = _compact(momentum_anchor)
    kinetic = _compact(kinetic_anchor)

    if 'momentum' not in momentum or 'p=mv' not in momentum:
        raise ValueError('Momentum definition p = mv is not established')

    accepted_energy_forms = (
        'k=1/2mv^2',
        'k=1/2mv2',
        'k=mv^2/2',
        'k=mv2/2',
        'k=0.5mv^2',
        'k=0.5mv2',
        'k=p^2/2m',
        'k=p2/2m',
    )
    if 'kinetic' not in kinetic or not any(
        form in kinetic for form in accepted_energy_forms
    ):
        raise ValueError('A supported kinetic-energy equation is not established')


def check_alignment(field: Mapping[str, str]) -> dict:
    '''Require exact frozen EN/MS/ZH text and matching conceptual slots.

    This is a text-alignment gate, not an independent translation review.
    In particular, none of the three questions explicitly says that
    momentum means its magnitude or that kinetic energy is positive.
    '''
    if not isinstance(field, Mapping):
        raise TypeError('Candidate field must be a mapping')
    if set(field) != set(FROZEN_FIELD):
        raise ValueError('Candidate must contain exactly en, ms and zh')

    result = {}
    for language, expected in FROZEN_FIELD.items():
        actual = field[language]
        if not isinstance(actual, str) or actual != expected:
            raise ValueError('Frozen candidate mismatch: ' + language)
        for concept, phrase in SEMANTIC_SLOTS[language].items():
            if phrase not in actual:
                raise ValueError('Missing semantic slot: ' + language + '/' + concept)
        result[language] = {
            'all_six_conceptual_slots_present': True,
            'matches_frozen_field_exactly': True,
            'answer': CORRECT_ANSWERS[language],
        }
    return result


def kinetic_energy(momentum_magnitude: Fraction, mass: Fraction) -> Fraction:
    '''Nonrelativistic K = |p|^2/(2m), with strictly positive mass.'''
    p = Fraction(momentum_magnitude)
    m = Fraction(mass)
    if m <= 0:
        raise ValueError('Mass must be positive')
    if p < 0:
        raise ValueError('Momentum magnitude cannot be negative')
    return p * p / (2 * m)


def fixed_energy_relation(
    initial_mass: Fraction,
    final_mass: Fraction,
    energy: Fraction,
) -> dict:
    '''Exact rational demonstration for increasing mass at fixed energy.'''
    m0 = Fraction(initial_mass)
    m1 = Fraction(final_mass)
    k = Fraction(energy)
    if m0 <= 0 or m1 <= m0:
        raise ValueError('Require 0 < initial_mass < final_mass')
    if k < 0:
        raise ValueError('Classical kinetic energy cannot be negative')

    p0_squared = 2 * m0 * k
    p1_squared = 2 * m1 * k
    return {
        'initial_momentum_magnitude_squared': str(p0_squared),
        'final_momentum_magnitude_squared': str(p1_squared),
        'mass_ratio': str(m1 / m0),
        'momentum_magnitude_ratio_squared': str(m1 / m0) if k > 0 else None,
        'magnitude_outcome': 'increases' if k > 0 else 'remains_zero',
        'speed_outcome': 'decreases' if k > 0 else 'remains_zero',
        'direction_outcome': 'not_determined',
    }


def build_proof(
    *,
    original_pdf: bytes,
    frozen_candidate: bytes,
    frozen_surface: bytes,
    field: Mapping[str, str],
    extracted_section_9_1: str,
    momentum_anchor: str,
    kinetic_anchor: str,
) -> dict:
    '''Build unsigned proof only after all supplied artifact hashes match.

    PDF bytes are hashed without reading files. The extracted text is a
    separate input whose genuine PDF origin cannot be certified here.
    The original-PDF reviewer must verify extraction, physics and context.
    '''
    _check_digest('Original Serway PDF', original_pdf, SOURCE_SHA256)
    _check_digest('Frozen candidate', frozen_candidate, CANDIDATE_SHA256)
    _check_digest('Frozen surface', frozen_surface, SURFACE_SHA256)
    check_source_witness(extracted_section_9_1, momentum_anchor, kinetic_anchor)
    alignment = check_alignment(field)

    # From p = mv and K = mv^2/2, for m > 0:
    # K = |p|^2/(2m), so |p|^2 = 2mK.
    # For the same K > 0, |p1|/|p0| = sqrt(m1/m0) > 1.
    # For K = 0, both momentum magnitudes are zero.
    demonstration = fixed_energy_relation(2, 8, 9)

    # Exact counterexamples use m0=2, K0=9, |p0|=6 and m1=8.
    # Maintaining the original energy requires |p1|=12.
    counterexamples = {
        'correct_new_p_12': str(kinetic_energy(Fraction(12), Fraction(8))),
        'unchanged_p_6': str(kinetic_energy(Fraction(6), Fraction(8))),
        'decreased_p_3': str(kinetic_energy(Fraction(3), Fraction(8))),
        'linear_mass_scaling_p_24': str(kinetic_energy(Fraction(24), Fraction(8))),
    }

    return {
        'task_id': TASK_ID,
        'base_head': BASE_HEAD,
        'activity': ACTIVITY,
        'surface': SURFACE,
        'source_sha256': SOURCE_SHA256,
        'candidate_sha256': CANDIDATE_SHA256,
        'surface_sha256': SURFACE_SHA256,
        'artifact_digest_checks': 'passed_for_supplied_bytes',
        'source_witness': 'equation_anchors_present_in_supplied_section_text',
        'source_text_provenance': 'not_independently_authenticated',
        'scientific_signoff': False,
        'review_status': 'PENDING_INDEPENDENT_ORIGINAL_PDF_REVIEW',
        'physical_scope': 'nonrelativistic_particle_positive_mass',
        'identity': 'K = |p|^2/(2m)',
        'derivation': 'p = mv; K = mv^2/2; therefore |p|^2 = 2mK',
        'fixed_positive_energy_result': '|p1|/|p0| = sqrt(m1/m0) > 1 for m1 > m0',
        'demonstration': demonstration,
        'numerical_counterexamples_energy': counterexamples,
        'invalid_alternatives': {
            'momentum_magnitude_constant': 'At m=8 and p=6, K=9/4 rather than 9.',
            'momentum_magnitude_decreases': 'At m=8 and p=3, K=9/16 rather than 9.',
            'momentum_magnitude_proportional_to_mass': 'At m=8 and p=24, K=36 rather than 9.',
            'momentum_direction_must_change': 'K determines magnitude, not direction.',
            'momentum_magnitude_always_increases': 'False when fixed K=0: p remains zero.',
        },
        'zero_energy_exception': fixed_energy_relation(2, 8, 0),
        'alignment': alignment,
        'language_qualification': 'All three frozen questions express the same conditional relation, but leave magnitude, positive kinetic energy and nonrelativistic applicability implicit.',
        'reviewer_action': 'Check exact original-PDF source and whether these qualifications or an explicit magnitude wording are required before accepting hints/1.',
    }
