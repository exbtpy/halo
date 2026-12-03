# v7 IF rows: decontamination vs IFEval and filter log



Source: allenai/tulu-3-sft-personas-instruction-following, license ODC-BY 1.0. Candidates after length filter (30-350 words, single turn): 20262.

Kept IF rows: 460 (Spanish replies: 65). Alonso replay rows from train_v5 (seed 42): 460. train_v7.jsonl: 920 rows (1:1).

IFEval test prompts checked: 541 (google/IFEval ifeval_input_data.jsonl).

Rejections while picking (a row is checked only until its stratum is full): {"postscript": 12, "not_spanish": 4, "title": 149, "ifeval_shared_8gram": 94, "capital": 62, "lowercase": 15, "json": 12, "comma": 26, "highlight": 3, "ai_or_provider_name": 3}

Kept rows: 0 exact/normalized matches, 0 shared 8-grams with any IFEval prompt, max word-3-gram Jaccard vs IFEval = 0.138 (threshold 0.3).

Constraint-type counts in kept rows: {"response language": 109, "length constraints:number of sentences": 66, "keywords:letter frequency": 52, "keywords:exclude words": 48, "include keywords": 47, "repeat the prompt": 46, "format:number of bullet lists": 44, "use quotation": 44, "length constraints:number of paragraphs": 43, "length constraints:number of words": 43, "case: frequency of capital words": 38, "format:use json format": 37, "keywords:frequency": 33, "content:number of placeholders": 32, "specific ending": 32, "length constraints:first word of the nth paragraph": 31, "punctuation:use no comma": 28, "case:in english and lowercase": 27, "format:number of highlighted sections": 27, " give two responses": 25, "content:include a postscript": 25, "in english and capital": 22, "format:choose one from options": 21, "format:number of sections": 20, "format:title": 16}
