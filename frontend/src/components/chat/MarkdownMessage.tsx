import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { ReactNode } from "react";

interface MarkdownMessageProps {
  content: string;
}

// Custom renderer for code blocks
function CodeBlock({
  inline,
  className,
  children,
}: {
  inline?: boolean;
  className?: string;
  children: ReactNode;
}) {
  if (inline) {
    return (
      <code className="bg-muted px-1.5 py-0.5 rounded text-sm font-mono text-destructive">
        {children}
      </code>
    );
  }

  return (
    <pre className="bg-muted p-3 rounded-lg overflow-x-auto my-2">
      <code className="text-sm font-mono text-foreground">{children}</code>
    </pre>
  );
}

// Custom renderers for better styling
const customRenderers = {
  h1: ({ children }: { children: ReactNode }) => (
    <h1 className="text-xl font-bold text-foreground mt-3 mb-2">{children}</h1>
  ),
  h2: ({ children }: { children: ReactNode }) => (
    <h2 className="text-lg font-bold text-foreground mt-3 mb-2">{children}</h2>
  ),
  h3: ({ children }: { children: ReactNode }) => (
    <h3 className="text-base font-bold text-foreground mt-2 mb-1">
      {children}
    </h3>
  ),
  code: CodeBlock,
  table: ({ children }: { children: ReactNode }) => (
    <table className="w-full border-collapse border border-border my-2">
      {children}
    </table>
  ),
  thead: ({ children }: { children: ReactNode }) => (
    <thead className="bg-muted">{children}</thead>
  ),
  th: ({ children }: { children: ReactNode }) => (
    <th className="border border-border px-2 py-1 text-left font-semibold">
      {children}
    </th>
  ),
  td: ({ children }: { children: ReactNode }) => (
    <td className="border border-border px-2 py-1">{children}</td>
  ),
  ul: ({ children }: { children: ReactNode }) => (
    <ul className="list-disc list-inside space-y-1 my-2">{children}</ul>
  ),
  ol: ({ children }: { children: ReactNode }) => (
    <ol className="list-decimal list-inside space-y-1 my-2">{children}</ol>
  ),
  li: ({ children }: { children: ReactNode }) => (
    <li className="text-sm">{children}</li>
  ),
  blockquote: ({ children }: { children: ReactNode }) => (
    <blockquote className="border-l-4 border-primary pl-3 italic text-muted-foreground my-2">
      {children}
    </blockquote>
  ),
  a: ({ href, children }: { href?: string; children: ReactNode }) => (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className="text-primary hover:underline"
    >
      {children}
    </a>
  ),
  hr: () => <hr className="my-3 border-border" />,
};

export function MarkdownMessage({ content }: MarkdownMessageProps) {
  return (
    <div className="prose prose-sm max-w-none text-foreground space-y-2">
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={customRenderers}>
        {content}
      </ReactMarkdown>
    </div>
  );
}
