export const pythonQuestions = {
  Beginner: [
    {
      id: 1,
      questionText: "Write a function that returns the sum of two numbers.",
      starterCode: "def add(a, b):\n    pass",
      testCases: [
        { input: "add(2,3)", output: 5, visible: true },
        { input: "add(0,0)", output: 0, visible: true },
        { input: "add(-1,1)", output: 0, visible: false },
        { input: "add(10,20)", output: 30, visible: false },
        { input: "add(5,5)", output: 10, visible: false },
      ],
    },
    {
      id: 2,
      questionText: "Return the square of a number.",
      starterCode: "def square(n):\n    pass",
      testCases: [
        { input: "square(2)", output: 4, visible: true },
        { input: "square(5)", output: 25, visible: true },
        { input: "square(0)", output: 0, visible: false },
        { input: "square(-3)", output: 9, visible: false },
        { input: "square(10)", output: 100, visible: false },
      ],
    },
    // add 3 more later
  ],

  "Intermediate 1": [],
  "Intermediate 2": [],
  "Specialist 1": [],
  "Specialist 2": [],
};
