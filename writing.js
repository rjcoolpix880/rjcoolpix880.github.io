// Loads project-writing.json, the one place all website text lives.
//
// To show a piece of writing on any page:
//   1. add <script src="/writing.js"></script>
//   2. put its id on an element: <p data-writing="madera-website-architecture"></p>
//
// In the JSON, \n is a line break, \n\n is a new paragraph and **text** is bold.

const writingReady = fetch('/project-writing.json').then(response => {
  if (!response.ok) throw new Error(`project-writing.json: ${response.status}`);
  return response.json();
});

// Turns the plain text from the JSON into HTML
function writingToHtml(text) {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\n/g, '<br>');
}

// Website text for one project. focus is 'brief', 'architecture' or 'technology'.
// Only final website pieces are used, so drafts and booklet text never show up on the site.
function websiteText(writing, projectID, focus) {
  return writing
    .filter(w => w.use === 'website' && w.status === 'final' && w.focus === focus && w.projectIDs.includes(projectID))
    .map(w => writingToHtml(w.text))
    .join('<br><br>');
}

// Fill in every element that has a data-writing id
document.addEventListener('DOMContentLoaded', () => {
  const elements = document.querySelectorAll('[data-writing]');
  if (elements.length === 0) return;

  writingReady
    .then(writing => {
      elements.forEach(element => {
        const piece = writing.find(w => w.id === element.dataset.writing);
        if (piece) {
          element.innerHTML = writingToHtml(piece.text);
        } else {
          console.error(`No writing found with id "${element.dataset.writing}"`);
        }
      });
    })
    .catch(error => console.error('Error loading writing:', error));
});
