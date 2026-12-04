# SPDX-License-Identifier: Apache-2.0
"""The editor schema for .6529-writer.json, using the installed checker's voices and rules."""

from __future__ import annotations

from . import rules
from .patterns import VOICES


def config_schema() -> dict:
    string = {"type": "string"}
    strings = {"type": "array", "items": string}
    reason = {"type": "string", "pattern": r"\S"}
    voice = {"$ref": "#/definitions/voice"}
    rule = {"$ref": "#/definitions/rule"}
    word_rule = {"$ref": "#/definitions/wordRule"}
    rule_list = {"type": "array", "items": rule}
    voice_map = {"type": "object", "additionalProperties": voice}
    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "title": "6529 Writer configuration",
        "type": "object",
        "additionalProperties": False,
        "definitions": {
            "voice": {"enum": list(VOICES)},
            "rule": {"enum": sorted(rules.ALL_RULE_IDS)},
            "wordRule": {"enum": sorted(rules.WORD_RULE_IDS)},
        },
        "properties": {
            "$schema": {**string, "description": "The schema file your editor reads."},
            "writer": {**string, "description": "The release this config was written for."},
            "comment": {"description": "A note for readers. The checker ignores this key."},
            "voices": {**voice_map, "description": "Map path patterns to voices. The first match wins."},
            "default_voice": {"allOf": [voice], "description": "The voice of a page with no matching path pattern."},
            "include": {**strings, "description": "Path patterns to check. The default is **/*.md."},
            "frozen": {"type": "object", "additionalProperties": reason,
                       "description": "Map each path pattern to the reason its files are skipped."},
            "word_lists": {
                "type": "object",
                "description": "Map each path pattern to the word rules its pages skip.",
                "additionalProperties": {"oneOf": [
                    {"const": "all"}, {"type": "array", "items": word_rule},
                ]},
            },
            "glossary": {"type": ["string", "null"], "pattern": r"\S",
                         "description": "The path to the repository's glossary."},
            "glossary_patterns": {**strings, "description": "Additional Python regular expressions for retired words."},
            "proper_nouns": {**strings, "description": "Names that word rules keep when capitalized."},
            "strict": {**rule_list, "description": "Rules that fail the check in place of the default strict set."},
            "relax": {"type": "object", "propertyNames": rule, "additionalProperties": reason,
                      "description": "Map rules to reasons for warning. opt-out and unreadable always fail."},
            "raise": {**rule_list, "description": "Additional rules that fail the check."},
            "json": {"type": "array", "items": {
                "type": "object", "required": ["files", "fields"], "additionalProperties": False,
                "properties": {
                    "files": {"oneOf": [string, strings], "description": "One file pattern or a list of patterns."},
                    "fields": {**voice_map, "description": "Map string keys to voices. Use * for other keys."},
                },
            }},
            "false_claims": {"type": "array", "items": {
                "type": "object", "required": ["claim", "why"], "additionalProperties": False,
                "properties": {
                    "claim": {**string, "pattern": r"\S",
                              "description": "A Python regular expression matching the claim."},
                    "why": {**string, "pattern": r"\S",
                            "description": "What makes this claim untrue for this repository."},
                },
            }},
        },
    }
