"""
Evaluation API V1 — REST endpoints for evaluation & grading.

Exposes grading, metrics, benchmarking, A/B testing, and dashboard
at /eval/v1/*.
"""

import logging
from typing import Any

logger = logging.getLogger("FusionAPI.Eval")


def register_eval_routes(app: Any):
    """Register evaluation REST API routes."""
    from flask import jsonify, request

    @app.route("/eval/v1/grade", methods=["POST"])
    def eval_grade():
        """Grade a response against expected output."""
        data = request.get_json(force=True)
        expected = data.get("expected", "")
        actual = data.get("actual", "")
        grader_type = data.get("grader", "fuzzy_match")
        threshold = data.get("threshold", 0.8)

        from python.evaluation.graders import StringGrader, SimilarityGrader, CodeGrader

        if grader_type == "exact":
            result = StringGrader.exact_match(expected, actual)
        elif grader_type == "contains":
            result = StringGrader.contains(expected, actual)
        elif grader_type == "regex":
            result = StringGrader.regex_match(expected, actual)
        elif grader_type == "fuzzy_match":
            result = SimilarityGrader.fuzzy_match(expected, actual, threshold)
        elif grader_type == "cosine":
            result = SimilarityGrader.cosine_similarity(expected, actual, threshold)
        elif grader_type == "levenshtein":
            result = SimilarityGrader.levenshtein(expected, actual)
        elif grader_type == "code_syntax":
            lang = data.get("language", "python")
            result = CodeGrader.syntax_check(actual, lang)
        else:
            result = SimilarityGrader.fuzzy_match(expected, actual, threshold)

        return jsonify({
            "passed": result.passed,
            "score": result.score,
            "grader": result.grader,
            "details": result.details,
        })

    @app.route("/eval/v1/metrics", methods=["POST"])
    def eval_metrics():
        """Compute NLP metrics between reference and candidate."""
        data = request.get_json(force=True)
        reference = data.get("reference", "")
        candidate = data.get("candidate", "")

        from python.evaluation.metrics import compute_all_metrics
        results = compute_all_metrics(reference, candidate)
        return jsonify({
            name: {"score": r.score, "details": r.details}
            for name, r in results.items()
        })

    @app.route("/eval/v1/datasets", methods=["GET"])
    def eval_list_datasets():
        from python.evaluation.benchmark import EvalDatasetManager
        mgr = EvalDatasetManager()
        return jsonify({"datasets": mgr.list_datasets()})

    logger.info("Evaluation V1 routes registered")
