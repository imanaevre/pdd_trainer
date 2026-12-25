const questions = JSON.parse(document.querySelector("#data").textContent);
const choices = document.querySelector("#choices");
const result = document.querySelector("#result");
const next = document.querySelector("#next");
let index = 0;
let score = 0;

function showQuestion() {
    const q = questions[index];
    document.querySelector("#topic").textContent = q.topic;
    document.querySelector("#number").textContent = "Вопрос " + (index + 1) + " из " + questions.length;
    const title = document.querySelector("#question");
    title.textContent = q.question;
    title.focus();
    result.hidden = true;
    next.hidden = true;
    choices.replaceChildren();
    [q.a, q.b, q.c].forEach((text, i) => {
        const button = document.createElement("button");
        button.textContent = text;
        button.onclick = () => checkAnswer(i + 1);
        choices.append(button);
    });
}

async function checkAnswer(choice) {
    const q = questions[index];
    const buttons = choices.querySelectorAll("button");
    buttons.forEach(button => button.disabled = true);
    const verdict = document.querySelector("#verdict");
    const explanation = document.querySelector("#explanation");
    try {
        const response = await fetch("/api/answer/" + q.id, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({choice: choice, version: q.version})
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail);
        const correct = data.correct === choice;
        if (correct) score++;
        buttons[data.correct - 1].classList.add("right");
        if (!correct) buttons[choice - 1].classList.add("wrong");
        result.className = correct ? "success" : "error";
        verdict.textContent = correct ? "Верно!" : "Ошибка. Правильный ответ — " + data.correct + ".";
        explanation.textContent = data.explanation;
        document.querySelector("#progress").value = index + 1;
        if (index + 1 === questions.length) next.textContent = "Показать результат";
        next.hidden = false;
    } catch (error) {
        result.className = "error";
        verdict.textContent = "Ответ не проверен";
        explanation.textContent = error.message || "Проверьте подключение и повторите попытку.";
        buttons.forEach(button => button.disabled = false);
    }
    result.hidden = false;
    result.scrollIntoView({block: "nearest"});
}

next.onclick = () => {
    index++;
    if (index < questions.length) {
        showQuestion();
    } else {
        document.querySelector("#quiz").hidden = true;
        document.querySelector("#summary").hidden = false;
        document.querySelector("#score").textContent =
            "Правильных ответов — " + score + " из " + questions.length +
            ". Ошибок — " + (questions.length - score) + ".";
        document.querySelector("#summary h2").focus();
    }
};

showQuestion();
