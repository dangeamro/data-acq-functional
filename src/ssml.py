#!/usr/bin/env python3
"""
SSML (Speech Synthesis Markup Language) is a subset of XML specifically
designed for controlling synthesis. You can see examples of how the SSML
should be parsed in the unit tests below.
"""

#
# DO NOT USE CHATGPT, COPILOT, OR ANY AI CODING ASSISTANTS.
# Conventional auto-complete and Intellisense are allowed.
#
# DO NOT USE ANY PRE-EXISTING XML PARSERS FOR THIS TASK - lxml, ElementTree, etc.
# You may use online references to understand the SSML specification, but DO NOT read
# online references for implementing an XML/SSML parser.
#

import re
from dataclasses import dataclass, field
from typing import List, Union, Dict

SSMLNode = Union["SSMLText", "SSMLTag"]

@dataclass
class SSMLTag:
    name: str
    attributes: Dict[str, str] = field(default_factory=dict)
    children: List[SSMLNode] = field(default_factory=list)

@dataclass
class SSMLText:
    text: str

def parseSSML(ssml: str) -> SSMLNode:
    ssml = ssml.strip()
    
    # Allow whitespace in tag names for parsing
    ssml = re.sub(r'<\s*', '<', ssml)
    ssml = re.sub(r'\s*>', '>', ssml)
    ssml = re.sub(r'</\s*', '</', ssml)

    # Overall structure validation
    if not re.match(r'^<speak\b', ssml) or not ssml.endswith('</speak>'):
        raise ValueError("SSML must be rooted in a single <speak> tag.")

    # Basic check for multiple top-level elements
    if ssml.count('<speak') > 1 or ssml.count('</speak>') > 1:
        # This is a simplification. A robust check would require parsing.
        if re.search(r'</speak>\s*<', ssml):
             raise ValueError("Multiple top-level tags are not allowed.")

    # Use a stack-based approach for parsing
    stack: List[SSMLTag] = []
    i = 0
    while i < len(ssml):
        # Look for the start of a tag
        if ssml[i] == '<':
            # Check for closing tag
            if ssml[i+1] == '/':
                match = re.match(r'</([a-zA-Z0-9_:]+)>', ssml[i:])
                if not match:
                    raise ValueError(f"Malformed closing tag at position {i}")
                
                tag_name = match.group(1)
                if not stack or stack[-1].name != tag_name:
                    raise ValueError(f"Mismatched closing tag: found </{tag_name}> but expected </{stack[-1].name}>")
                
                closed_tag = stack.pop()
                if stack:
                    stack[-1].children.append(closed_tag)
                else: # This should be the root speak tag
                    if tag_name != 'speak':
                         raise ValueError("Root tag must be <speak>")
                    i += match.end()
                    # After the root is closed, there should be no more content
                    if i < len(ssml) and not ssml[i:].isspace():
                        raise ValueError("Content found after root element is closed.")
                    return closed_tag
                
                i += match.end()
                continue

            # It's an opening tag
            match = re.match(r'<([a-zA-Z0-9_:]+)([^>]*)>', ssml[i:])
            if not match:
                raise ValueError(f"Malformed opening tag at position {i}")

            tag_name = match.group(1)
            attr_str = match.group(2)
            
            # Validate and parse attributes
            attributes = {}
            if attr_str.strip():
                # Stricter attribute parsing
                if not re.fullmatch(r'(\s+[a-zA-Z0-9_:-]+\s*=\s*"[^"]*"\s*)*', attr_str):
                    raise ValueError(f"Malformed attributes in <{tag_name}> tag")
                attributes = {k: v for k, v in re.findall(r'([a-zA-Z0-9_:-]+)\s*=\s*"([^"]*)"', attr_str)}

            new_tag = SSMLTag(name=tag_name)
            new_tag.attributes = attributes
            stack.append(new_tag)
            
            i += match.end()
        else: # It's text content
            next_tag_start = ssml.find('<', i)
            if next_tag_start == -1: # Should not happen if SSML is valid
                raise ValueError("Unclosed tags in SSML")
            
            text = ssml[i:next_tag_start]
            if text.strip() and not stack:
                raise ValueError("Text nodes cannot be at the root level.")

            if stack:
                # Unescape XML characters for text nodes
                stack[-1].children.append(SSMLText(unescapeXMLChars(text)))
            
            i = next_tag_start

    if stack:
        raise ValueError("Unclosed tags in SSML")
    
    # This
def ssmlNodeToText(node: SSMLNode) -> str:
    if isinstance(node, SSMLText):
        return escapeXMLChars(node.text)
    elif isinstance(node, SSMLTag):
        attrs = "".join([f' {k}="{v}"' for k, v in sorted(node.attributes.items())])
        children_text = "".join(ssmlNodeToText(child) for child in node.children)
        return f"<{node.name}{attrs}>{children_text}</{node.name}>"
    return ""

def unescapeXMLChars(text: str) -> str:
    return text.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")

def escapeXMLChars(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")