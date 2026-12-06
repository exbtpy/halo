# v7c IF prompt selection



Source: `allenai/tulu-3-sft-personas-instruction-following`, ODC-BY 1.0. Source replies are used for length and automatic constraint checks, then discarded.

Candidates after the 30–350 word, two-message filter: 20262.

Selected prompts: 1100 (Spanish replies among source rows: 112). Selection seed: 42; target: 40 per constraint type and up to 100 Spanish prompts.

IFEval prompts checked: 541.

Rejected during selection: {"ai_or_provider_name": 5, "capital": 145, "comma": 57, "highlight": 18, "ifeval_shared_8gram": 272, "json": 35, "lowercase": 54, "not_spanish": 9, "postscript": 55, "title": 387}

Decontamination: 0 normalized matches, 0 shared 8-grams, maximum word 3-gram Jaccard 0.138 (rejection threshold 0.3).

Constraint counts: {"response language": 208, "length constraints:number of sentences": 135, "include keywords": 115, "length constraints:number of words": 113, "repeat the prompt": 113, "keywords:exclude words": 111, "use quotation": 111, "keywords:letter frequency": 106, "format:number of bullet lists": 106, "specific ending": 102, "length constraints:number of paragraphs": 95, "format:use json format": 89, "case: frequency of capital words": 87, "punctuation:use no comma": 80, "length constraints:first word of the nth paragraph": 80, "keywords:frequency": 80, "content:number of placeholders": 76, " give two responses": 63, "format:number of highlighted sections": 63, "content:include a postscript": 61, "case:in english and lowercase": 55, "format:number of sections": 54, "format:choose one from options": 54, "in english and capital": 49, "format:title": 40}
