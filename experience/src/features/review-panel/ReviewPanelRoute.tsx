import { useParams } from "react-router";
import { NotFound } from "../../shell/pages/pages";
import { ReviewPanel } from "./ReviewPanel";

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

/** `/reviews/:reviewItemId` (default export: the route registry loads it lazily). */
export default function ReviewPanelRoute() {
  const { reviewItemId } = useParams();
  if (!reviewItemId || !UUID.test(reviewItemId)) return <NotFound />;
  return <ReviewPanel reviewItemId={reviewItemId} />;
}
