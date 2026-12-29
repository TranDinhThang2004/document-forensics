# Semantic Features v1

The semantic module compares an original and modified text fragment with
optional context for each side. It returns deterministic features for
experiments and the Analyze API. Auto mode uses local multilingual MiniLM
ONNX with mean pooling and L2 normalization when installed. The analysis
report groups identical paragraph or cell pairs and links their change IDs.
It overrides the initial band for changed numbers and selected obligation
or negation tokens. Similarity is null for missing text on either side.

- schema_version is semantic-features-v1.
- backend identifies the ONNX model, optional SentenceTransformer model or the built-in
  hash-char-ngram-v1 fallback.
- embedding_dimension records the vector size.
- similarity is cosine similarity between normalized embeddings.
- context_used records whether context was included in the encoded input.
- lexical records token counts, additions, removals, token Jaccard and length ratio.
- semantic_impact is a transparent LOW/MEDIUM/HIGH development heuristic.

The heuristic is not a tampering probability and is not a trained classifier.
Model configuration comes from SemanticConfig or the corresponding
DOCFORENSICS_SEMANTIC_* environment variables.

batch_compare encodes all originals and modified texts in one backend call.
The built-in fallback uses Unicode case-folded character n-grams hashed into a
fixed-size vector. It has no model download and supports CPU-only environments.
