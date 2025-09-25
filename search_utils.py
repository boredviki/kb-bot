import re

# Column mapping and regex patterns for fallback search
COL_MAP = {
    'status': r'STATUS:?\s*([^|]+)',
    'developer': r'DEVELOPER:?\s*([^|]+)',
    'reviewer': r'REVIEWER:?\s*([^|]+)',
    'tester': r'TESTER:?\s*([^|]+)',
    'system name': r'SYSTEM NAME:?\s*([^|]+)',
    'ssr': r'SSR#/ INC#:?\s*([^|]+)',
    'ctrf': r'CTRF#:?\s*([^|]+)',
    'name': r'name:?\s*([^|]+)',
    'birthday': r'birthday:?\s*([^|]+)',
    'nickname': r'nickname:?\s*([^|]+)',
}

REF_PATTERNS = [
    r'CTRF#\d{4}-\d+',
    r'INC-\d+',
    r'SSR-\d+',
    r'SYSTEM NAME:?\s*([\w\s-]+)'
]

def smart_search_filter(query, metadata):
    """
    Intelligently filter metadata based on query intent and document types.
    Returns filtered metadata for more targeted search.
    """
    query_lower = query.lower()
    
    # Determine query intent and preferred document types
    preferred_doc_types = []
    
    # CTRF-related queries
    if any(term in query_lower for term in ['ctrf', 'status', 'developer', 'reviewer', 'tester']):
        preferred_doc_types.append('ctrf_records')
    
    # Population/People queries  
    if any(term in query_lower for term in ['nickname', 'birthday', 'name', 'person', 'people']):
        preferred_doc_types.append('population_data')
    
    # Product queries
    if any(term in query_lower for term in ['product', 'price', 'category', 'inventory']):
        preferred_doc_types.append('product_data')
    
    # Document-specific queries
    if any(term in query_lower for term in ['pdf', 'document', 'report']):
        preferred_doc_types.extend(['pdf_document', 'word_document', 'text_document'])
    
    # If no specific type detected, return all metadata
    if not preferred_doc_types:
        return metadata
    
    # Filter metadata by preferred document types
    filtered_metadata = []
    for entry in metadata:
        doc_type = entry.get('doc_type', 'general_document')
        if doc_type in preferred_doc_types:
            filtered_metadata.append(entry)
    
    # If filtered result is empty, fall back to all metadata
    return filtered_metadata if filtered_metadata else metadata

def get_document_type_summary(metadata):
    """
    Provide a summary of available document types in the knowledge base.
    """
    doc_types = {}
    for entry in metadata:
        doc_type = entry.get('doc_type', 'general_document')
        if doc_type not in doc_types:
            doc_types[doc_type] = 0
        doc_types[doc_type] += 1
    
    summary = []
    for doc_type, count in doc_types.items():
        type_name = doc_type.replace('_', ' ').title()
        summary.append(f"{type_name}: {count} entries")
    
    return "Available data types in knowledge base:\n" + "\n".join(summary)

def extract_row_details(q, metadata):
    """
    Given a user query and metadata, extract requested columns for any reference value found in the query.
    Returns answer string or None if not found.
    Uses smart filtering to improve search efficiency.
    """

    # Apply smart filtering to focus search on relevant document types
    filtered_metadata = smart_search_filter(q, metadata)

    # Identify requested columns (e.g., developer)
    requested = [col for col in COL_MAP if col in q.lower()]
    if not requested:
        requested = ['status']

    # Birthday extraction logic
    if 'birthday' in q.lower() or 'when is the birthday' in q.lower():
        # Try to extract the name from the query
        name_match = re.search(r'birthday of ([\w\s]+)', q, re.IGNORECASE)
        if name_match:
            person_name = name_match.group(1).strip().lower()
            for entry in filtered_metadata:
                entry_text = entry['text'].lower()
                name_val = re.search(COL_MAP['name'], entry_text)
                birthday_val = re.search(COL_MAP['birthday'], entry_text)
                if name_val and birthday_val:
                    # Flexible matching: ignore case, allow partial match
                    entry_name = name_val.group(1).strip().lower()
                    if person_name in entry_name or entry_name in person_name:
                        birthday = birthday_val.group(1).strip()
                        # Clean up datetime format if present
                        if ' 00:00:00' in birthday:
                            birthday = birthday.replace(' 00:00:00', '')
                        return f"{name_val.group(1).strip()}'s birthday is {birthday}"
        return "Birthday information not found."

    # Handle name-based queries (e.g., "what is the nickname of Victoria Kintanar?")
    name_patterns = [
        r'(?:nickname|birthday)\s+of\s+([\w\s]+)',  # "nickname of Victoria Kintanar"
        r'([\w\s]+)\'s?\s+(?:nickname|birthday)',    # "Victoria Kintanar's nickname" 
        r'what\s+is\s+(?:the\s+)?(?:nickname|birthday)\s+(?:of\s+)?([\w\s]+)',  # "what is the nickname of Victoria Kintanar"
    ]
    
    for pattern in name_patterns:
        name_match = re.search(pattern, q, re.IGNORECASE)
        if name_match:
            person_name = name_match.group(1).strip().lower()
            # Clean up the name (remove question marks, etc.)
            person_name = re.sub(r'[?.,!]', '', person_name).strip()
            
            # Find the matching entry
            for entry in filtered_metadata:
                entry_text = entry['text'].lower()
                name_val = re.search(COL_MAP['name'], entry_text, re.IGNORECASE)
                if name_val:
                    entry_name = name_val.group(1).strip().lower()
                    # Exact name matching (case-insensitive)
                    if person_name == entry_name:
                        # Extract the requested information
                        result_values = []
                        for col in requested:
                            pattern = COL_MAP[col]
                            value_match = re.search(pattern, entry['text'], re.IGNORECASE)
                            if value_match:
                                value = value_match.group(1).strip()
                                result_values.append(f"{col}: {value}")
                        
                        if result_values:
                            return f"{name_val.group(1).strip()}'s {', '.join(result_values)}"
            
            return f"Information for {person_name} not found."

    # Identify filter conditions (e.g., status 'In Progress')
    filters = []
    for col in COL_MAP:
        # Look for "with <col> '<value>'" or "where <col> is '<value>'"
        pat = re.compile(rf"(?:with|where)?\s*{col}[\s:]*['\"]?([^'\"|]+)['\"]?", re.IGNORECASE)
        m = pat.search(q)
        if m:
            filters.append((col, m.group(1).strip()))

    # If no reference, try combined filters
    results = []
    for entry in filtered_metadata:
        entry_text = entry['text']
        match = True
        for col, val in filters:
            pattern = COL_MAP[col]
            value_match = re.search(pattern, entry_text, re.IGNORECASE)
            value = value_match.group(1).strip() if value_match else ''
            # Match must be exact (case-insensitive, strip spaces)
            if value.lower().strip() != val.lower().strip():
                match = False
                break
        if match:
            values = []
            for col in requested:
                pattern = COL_MAP[col]
                value_match = re.search(pattern, entry_text, re.IGNORECASE)
                value = value_match.group(1).strip() if value_match else 'Unknown'
                values.append(f"{col}: {value}")
            source = entry.get('source', 'Unknown')
            chunk_id = entry.get('chunk', '?')
            results.append(f"{', '.join(values)} (Source: {source}, chunk {chunk_id})")

    if results:
        return "\n".join(results)

    # Fallback: multi-reference extraction (CTRF#, INC#, SSR#)
    ctrf_refs = re.findall(r'2025-\d{5}', q)
    # Also support CTRF# prefix
    ctrf_refs += re.findall(r'CTRF#\d{4}-\d{5}', q, re.IGNORECASE)
    # Remove duplicates and normalize
    ctrf_refs = list(set([r.upper().replace('CTRF#', '') for r in ctrf_refs]))
    results = []
    if ctrf_refs:
        for ref_val in ctrf_refs:
            found = False
            for entry in metadata:
                entry_text = entry['text'].upper().replace(' ', '')
                # Normalize for matching
                if f'CTRF#{ref_val}' in entry_text or ref_val in entry_text:
                    values = []
                    # Exclude 'ctrf' from output since we're already showing CTRF# in the prefix
                    cols_to_show = [col for col in (requested if requested else ['status']) if col != 'ctrf']
                    for col in cols_to_show:
                        pattern = COL_MAP[col]
                        value_match = re.search(pattern, entry['text'], re.IGNORECASE)
                        value = value_match.group(1).strip() if value_match else 'Unknown'
                        values.append(f"{col}: {value}")
                    results.append(f"CTRF#{ref_val}: {', '.join(values)}")
                    found = True
                    break
            if not found:
                results.append(f"CTRF#{ref_val}: Not found")
        return "\n".join(results)
    # Original single reference logic for other types
    found_ref = None
    for pat in REF_PATTERNS:
        found_ref = re.search(pat, q, re.IGNORECASE)
        if found_ref:
            break
    if found_ref:
        ref_val = found_ref.group(0).replace(' ', '').upper()
        for entry in metadata:
            entry_text = entry['text'].replace(' ', '').upper()
            if ref_val in entry_text:
                values = []
                for col in requested:
                    pattern = COL_MAP[col]
                    value_match = re.search(pattern, entry['text'], re.IGNORECASE)
                    value = value_match.group(1).strip() if value_match else 'Unknown'
                    values.append(f"{col}: {value}")
                return f"For {ref_val}, " + ", ".join(values)
    return None

def extract_row_details_with_context(q, metadata, previous_context=None):
    """
    Enhanced version of extract_row_details that handles follow-up questions using previous context.
    Returns (answer, new_context) tuple.
    """
    if previous_context is None:
        previous_context = {}
    
    # Check for follow-up questions first
    if is_followup_question(q) and 'last_person' in previous_context:
        # Handle follow-up questions about people
        last_person = previous_context['last_person']
        
        # Check if asking about birthday
        if any(word in q.lower() for word in ['birthday', 'born', 'birth']):
            # Search for birthday information for the last person mentioned
            filtered_metadata = smart_search_filter(f"birthday of {last_person}", metadata)
            for entry in filtered_metadata:
                entry_text = entry['text'].lower()
                name_val = re.search(COL_MAP['name'], entry_text)
                birthday_val = re.search(COL_MAP['birthday'], entry_text)
                if name_val and birthday_val:
                    entry_name = name_val.group(1).strip().lower()
                    if last_person.lower() in entry_name or entry_name in last_person.lower():
                        birthday = birthday_val.group(1).strip()
                        # Clean up datetime format if present
                        if ' 00:00:00' in birthday:
                            birthday = birthday.replace(' 00:00:00', '')
                        return f"{name_val.group(1).strip()}'s birthday is {birthday}", previous_context
            return "Birthday information not found.", previous_context
            
        # Check if asking about other attributes
        requested = [col for col in COL_MAP if col in q.lower()]
        if requested:
            filtered_metadata = smart_search_filter(f"{' '.join(requested)} of {last_person}", metadata)
            for entry in filtered_metadata:
                entry_text = entry['text'].lower()
                name_val = re.search(COL_MAP['name'], entry_text)
                if name_val:
                    entry_name = name_val.group(1).strip().lower()
                    if last_person.lower() in entry_name or entry_name in last_person.lower():
                        result_values = []
                        for col in requested:
                            pattern = COL_MAP[col]
                            value_match = re.search(pattern, entry['text'], re.IGNORECASE)
                            if value_match:
                                value = value_match.group(1).strip()
                                result_values.append(f"{col}: {value}")
                        if result_values:
                            return f"{name_val.group(1).strip()}'s {', '.join(result_values)}", previous_context
    
    # Try the original function
    answer = extract_row_details(q, metadata)
    new_context = dict(previous_context)  # Copy previous context
    
    if answer:
        # Extract any CTRF# references from the answer to update context
        ctrf_matches = re.findall(r'CTRF#(\d{4}-\d{5})', answer, re.IGNORECASE)
        if ctrf_matches:
            new_context['last_ctrf'] = f"CTRF#{ctrf_matches[0]}"
            new_context['last_entity_type'] = 'ctrf'
        
        # Extract person name from the answer to update context
        person_matches = re.findall(r"([A-Za-z\s]+)'s (?:nickname|birthday|name)", answer)
        if person_matches:
            new_context['last_person'] = person_matches[0].strip()
            new_context['last_entity_type'] = 'person'
        
        # Also check for person names in different formats
        if not person_matches:
            # Check for patterns like "victoria kintanar's name: victoria kintanar, nickname: viki"
            name_nickname_match = re.search(r"([A-Za-z\s]+)'s name: ([A-Za-z\s]+), nickname:", answer)
            if name_nickname_match:
                new_context['last_person'] = name_nickname_match.group(2).strip()
                new_context['last_entity_type'] = 'person'
        
        # Clean up birthday format in the answer
        if 'birthday is' in answer and ' 00:00:00' in answer:
            answer = answer.replace(' 00:00:00', '')
        
        return answer, new_context
    
    # Check if this might be a follow-up question about CTRF
    if is_followup_question(q) and 'last_ctrf' in previous_context:
        # Try to answer the question in the context of the last referenced CTRF
        last_ctrf = previous_context['last_ctrf']
        contextual_query = f"{q} for {last_ctrf}"
        
        # Try the enhanced query
        contextual_answer = extract_row_details(contextual_query, metadata)
        if contextual_answer:
            return contextual_answer, new_context
    
    return None, new_context

def is_followup_question(q):
    """
    Detect if a question is likely a follow-up question.
    Follow-up indicators:
    - Starts with question words but no specific reference (CTRF#, etc.)
    - Contains pronouns like "it", "this", "that", "her", "his", "their"
    - Asks for specific attributes without mentioning the entity
    """
    q_lower = q.lower().strip()
    
    # Common follow-up question patterns
    followup_patterns = [
        r'^(who is|what is|when is|where is|how is)',  # Question words at start
        r'^(developer|tester|reviewer|status|system name)',  # Direct attribute requests
        r'\b(it|this|that|they|them|her|his|their|she|he)\b',  # Pronouns indicating reference
        r'^(who|what|when|where|how)\s',  # Question words with space
        r'^when is (her|his|their)',  # Possessive pronouns with time questions
    ]
    
    # Check if question matches follow-up patterns
    for pattern in followup_patterns:
        if re.search(pattern, q_lower):
            # But make sure it doesn't contain explicit references
            if not re.search(r'(ctrf#|inc-|ssr-)', q_lower):
                return True
    
    return False
