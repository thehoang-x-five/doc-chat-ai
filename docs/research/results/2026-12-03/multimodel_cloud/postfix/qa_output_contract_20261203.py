"""Source-count-bound output contract; the existing scorer/parser is unchanged."""
from itertools import combinations


def answer_schema(source_count):
    if type(source_count) is not int or not 0 <= source_count <= 5:
        raise ValueError('QA_SOURCE_COUNT_OUTSIDE_LOCKED_TOP5')
    citations = [''] + [' '.join('[' + str(i) + ']' for i in subset)
                        for size in range(1, source_count + 1)
                        for subset in combinations(range(1, source_count + 1), size)]
    return {'type': 'object', 'properties': {
        'answers': {'type': 'array', 'items': {'type': 'string'}, 'maxItems': 100},
        'citations': {'type': 'string', 'enum': citations}},
        'required': ['answers', 'citations'], 'additionalProperties': False}


def source_contract(source_count):
    answer_schema(source_count)
    return ('Exactly ' + str(source_count) + ' sources are supplied for this request. '
        + ('No source citations exist: citations must be the empty string. '
           'Answer from general knowledge only if known; otherwise use an empty answers list.'
           if source_count == 0 else
           'Use only these numbered sources. Keep answer entities separate from citation markers. '
           'Citations must be one string with valid ascending source markers, or the empty string.'))
