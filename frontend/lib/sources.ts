// Turns the citations in an answer into short numbers and a list of sources.

// Matches the format our backend writes, such as "[Paper title, version 7, clause 7]".
const CITATION = /\[([^[\]]+, version [^[\]]+)\]/g;

/** "Limit is 5M [Paper, version 7, clause 9]" becomes "Limit is 5M [1]". */
export function splitSources(answer: string) {
  const sources: string[] = [];

  // replace() runs this function on every citation it finds.
  const text = answer.replace(CITATION, (_match, source: string) => {
    // The same source keeps the same number each time.
    if (!sources.includes(source)) sources.push(source);
    return `[${sources.indexOf(source) + 1}]`;
  });

  return { text, sources };
}
