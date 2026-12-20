const search = document.querySelector("input");
const rows = document.querySelectorAll("tbody tr");

function filterEvents() {
    const query = search.value.trim().toLowerCase();
    let visible = 0;
    for (const row of rows) {
        row.hidden = !row.textContent.toLowerCase().includes(query);
        if (!row.hidden) visible++;
    }
    document.querySelector("#count").textContent = visible + " / " + rows.length;
}

search.addEventListener("input", filterEvents);
filterEvents();
