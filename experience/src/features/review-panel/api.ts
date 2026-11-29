import { apiRequest } from "../../shell/api/apiClient";
import type { ReviewDecisionAction, ReviewDecisionReasonCode, ReviewDecisionReceipt, ReviewItem } from "./types";

export { ApiError } from "../../shell/api/apiClient";

export async function fetchReviewItem(reviewItemId: string): Promise<ReviewItem> {
  return apiRequest<ReviewItem>(`/reviews/${reviewItemId}`);
}

export async function fetchSourcePdf(artifactId: string): Promise<ArrayBuffer> {
  return apiRequest<ArrayBuffer>(`/content/${artifactId}/files/source.pdf`, {
    responseType: "arrayBuffer",
  });
}

export interface SubmitDecisionInput {
  reviewItemId: string;
  action: ReviewDecisionAction;
  assertionVersion: number;
  reasonCode?: ReviewDecisionReasonCode;
  correctedValue?: Record<string, unknown>;
  evidence?: ReviewItem["evidence"];
  reviewerComment?: string;
}

export async function submitReviewDecisions(
  reviewBatchId: string,
  decisions: SubmitDecisionInput[],
): Promise<ReviewDecisionReceipt> {
  return apiRequest<ReviewDecisionReceipt>(`/reviews/batches/${reviewBatchId}/decisions`, {
    method: "POST",
    label: "Review decision",
    body: {
      decisions: decisions.map((decision) => ({
        review_item_id: decision.reviewItemId,
        action: decision.action,
        assertion_version: decision.assertionVersion,
        reason_code: decision.reasonCode ?? null,
        corrected_value: decision.correctedValue ?? null,
        evidence: decision.evidence ?? null,
        reviewer_comment: decision.reviewerComment ?? null,
      })),
    },
  });
}
