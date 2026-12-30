import Link from "next/link";
import { notFound } from "next/navigation";
import { ApiError, getAiStatus, getPlayer, getQuiz, getSpar, getTopic } from "../lib/api";
import { mdToHtml } from "../lib/md";
import type { Resource } from "../lib/types";
import Checks from "./Checks";
import Fold from "./Fold";
import IdeaDots from "./IdeaDots";
import OracleDock from "./OracleDock";
import QuickCheck from "./QuickCheck";
import Stars from "./Stars";
import TestButton from "./TestButton";

const TYPE: Record<Resource["type"], string> = { doc: "Read", video: "Watch", lab: "Lab", paper: "Paper", tool: "Tool" };

/** A topic page. Curriculum topics and Workshop lessons share it. */
export default async function TopicView({ id }: { id: string }) {
  const topic = await getTopic(id).catch((err) => {
    if (err instanceof ApiError && err.status === 404) notFound();
    throw err;
  });
  const [player, ai, spar, quiz] = await Promise.all([getPlayer(), getAiStatus(), topic.ideas.length ? getSpar(id) : null, getQuiz(id)]);
  const result = player.cleared[`topic:${topic.id}`];
  const written = topic.written_by;
  const path = written ? null : player.path[topic.track.id];
  const later = path?.topics[topic.id] === "later";
  const trackPage = written ? "/workshop" : `/track/${topic.track.id}`;
  const base = topic.href.slice(0, topic.href.lastIndexOf("/"));

  const practised = spar && spar.turns.length > 1;

  // A topic starts by asking whether you know it already. Nothing else is on the page until then.
  if (quiz.questions.length && !quiz.taken && !result && !practised) {
    return (
      <div className="mx-auto max-w-3xl">
        <p className="text-sm text-neutral-500"><Link href={trackPage} className="hover:text-accent-400">{topic.track.title}</Link></p>
        <h1 className="mb-6 mt-2 page-title">{topic.title}</h1>
        <QuickCheck topicId={topic.id} questions={quiz.questions} practise={spar && ai.available ? `${topic.href}/spar` : null} drill={written ? null : `${topic.href}/drill`} />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl">
      <article>
        <p className="text-sm text-neutral-500"><Link href={trackPage} className="hover:text-accent-400">{topic.track.title}</Link></p>
        <h1 className="mt-2 flex flex-wrap items-center gap-3 page-title">
          {topic.title}
          {result && <Stars count={result.stars} />}
        </h1>
        {quiz.passed && !result && <p className="mt-3 text-sm text-emerald-300">✓ Quick check passed</p>}
        {practised && <p className="mt-3"><IdeaDots ideas={spar.ideas} /></p>}

        <div className="mt-5 flex flex-wrap items-center gap-3">
          {spar && (ai.available
            ? <Link href={`${topic.href}/spar`} className={result ? "btn-quiet" : "btn-primary"}>Practise</Link>
            : <Link href="/settings#ai" className="btn-primary">Connect a model</Link>)}
          {!written && <Link href={`${topic.href}/drill`} className="btn-quiet">Drill</Link>}
          {!later && <TestButton tier="topic" targetId={topic.id} label={result ? "Test again" : "Take the test"} quiet={Boolean(result) || Boolean(spar && !spar.ready)} />}
        </div>
        {later && <p className="mt-3 text-sm text-neutral-500">Its test opens once the topics before it are checked off.</p>}

        <p className="mb-6 mt-8 max-w-[68ch] leading-7 text-neutral-300">{topic.summary}</p>

        <div className="border-t border-neutral-800">
          {!topic.draft && (
            <Fold title="Deep dive" id="deep-dive">
              <div className="md" dangerouslySetInnerHTML={{ __html: mdToHtml(topic.explanation) }} />
            </Fold>
          )}
          {topic.checks.length > 0 && (
            <Fold title="Check yourself" meta={topic.checks.length} id="checks">
              <Checks checks={topic.checks} />
            </Fold>
          )}
          {topic.resources.length > 0 && (
            <Fold title="Links" meta={topic.resources.length} id="links">
              <ul className="space-y-2 text-sm">
                {topic.resources.map((resource) => (
                  <li key={resource.url} className="flex flex-wrap items-baseline justify-between gap-x-4">
                    <a href={resource.url} target="_blank" rel="noopener noreferrer" className="link">{resource.title}</a>
                    {resource.type !== "doc" && <span className="text-neutral-500">{TYPE[resource.type]}</span>}
                  </li>
                ))}
              </ul>
            </Fold>
          )}
        </div>

        {(topic.prev || topic.next) && (
          <nav className="mt-6 flex justify-between gap-4 text-sm text-neutral-500" aria-label="Topics in this module">
            {topic.prev ? <Link href={`${base}/${topic.prev}`} className="hover:text-neutral-200">← Previous</Link> : <span />}
            {topic.next && <Link href={`${base}/${topic.next}`} className="hover:text-neutral-200">Next →</Link>}
          </nav>
        )}
      </article>
      <OracleDock name={player.names.tutor} topicId={topic.id} available={ai.available} />
    </div>
  );
}
