import { Link, useParams } from "react-router-dom";
import { Any, enc, useApi } from "../api";
import AnswerPanels from "../components/Answer";
import { Empty, Skeleton } from "../components/bits";

export default function AnswerPage() {
  const { name = "" } = useParams();
  const { data } = useApi<Any>(`/api/runs/${enc(name)}/questions`, name);
  const open = data?.questions.filter((q: Any) => q.valid && !q.answered) || [];
  return (
    <main className="page" style={{ maxWidth: 760 }}>
      <Link to={`/runs/${enc(name)}`} className="s13">← {name}</Link>
      {!data && <Skeleton h={300} />}
      {data && open.map((q: Any) => <h1 key={q.path}>{q.title}</h1>)}
      {open.length > 0 && <section className="card warn-card"><AnswerPanels name={name} /></section>}
      {data && !open.length && <Empty action={<Link className="btn" to={`/runs/${enc(name)}`}>Open {name}</Link>}>No question waits in {name}.</Empty>}
    </main>
  );
}
