# **Tasty-Bytes**

Project made by:
* Moșneag Sara 325CC
* Rachieru Luiza 325CC
* Stoica Izabela 325CC

## **App description**
Tasty-Bytes is a web interface developed to help its users to pick a recipe based on a list of selected ingredients. Though we included some default recipes, the program is written so that it can support personalized ideas, adding them to the local database. There is also an additional feature that calculates the nutritional value of every dish, making it easier to find balanced (and tasty!) meals.

### **Link to github**
https://github.com/saram-23/Tasty-Bytes

### **Programming languages and technologies**
Python
SQLite
Jinja2
FastAPI
Tailwind CSS styling
HTML
.JSON
JavaScript

### **How to run the code**
* Using the provided Makefile:
- first time setup (creates .venv and installs dependencies):
make install
run the application
make dev (with auto-reload)
make run (without auto-reload)
follow the link:
http://127.0.0.1:8000
- you can also do it manually
    - create the database: 
        python3 db.py
        make sure you have an active virtual environment: 
        python -m venv .venv
        source .venv/bin/activate
    - run the code:
        uvicorn app:app --reload
        follow the link:
        http://127.0.0.1:8000

### **Sharing the workload**
* Moșneag Sara:
- creating the database (db.py, ingredients.json, recipes.json)
- adding a new recipe (add.py, modified ./templates/recipe_new.html to 
    - support error messages
    - have a button to delete ingredients
    - remember the completed values in case the submission is rejected)
- viewing the details of the recipe (show.py)
- the general information from this document; everyone was responsible for the information regarding their own code

* Racheru Luiza:
- creating the nutritional statistics calculator (nutrition.py: calorie and macronutrient totals and per-serving calculations, unit-to-gram conversions)
- creating the initial FastAPI web application (app.py)
- creating the Jinja2 HTML templates (templates/base.html, templates/index.html, templates/results.html, templates/recipe_detail.html, templates/recipe_new.html)
- writing the unit tests for nutrition and templates (tests/test_nutrition_and_templates.py)
- merging the code on GitHub
- Makefile

* Stoica Izabela:
- creating the recipe recommendation engine (recommender.py: ingredient matching, match percentage calculation, missing ingredients tracking, max prep time filter, strict 100% match mode, and result ranking)
- integrating the recommender into the FastAPI application (app.py: updating / and /recipes/match routes to support max_time and strict_mode filters)
- updating the Jinja2 HTML templates (templates/index.html and templates/results.html: added Select Visible button, max prep time dropdown, strict mode checkbox, selected ingredients summary, and missing ingredients alerts)

### **Difficulties and how we fixed them**
* creating the database
when viewing the details of one of the default recipes, there were no ingredients listed and all the nutritional values were null. This wasn’t an issue for the custom recipes. Later we figured out that the relational table recipe_ingredients was never actually populated in db.py because we were mapping the ingredient and recipe ids without first closing the connection to the database. So we were asking for information before it was even saved, and without the recipe ids and ingredient ids there was no real connection between them. The solution was to close the connection before mapping the ids and open it again to populate the table.

* adding a new ingredient
at some point, when having to look over the code in nutrition.py, we realized that accepting an unknown type of unit would render the whole nutritional feature useless. To solve this problem, we added a check in our code (add.py, db.py) to only accept the units that our program could handle.

* calculating nutritional values
when computing the macro percentages for a recipe, rounding proteins, carbohydrates, and fats separately could make them add up to 99% or 101% instead of 100%. Also, different units like kg, mg, ml, or l needed to be converted consistently into grams before calculating totals and per-serving values. To fix this, we added a unit-to-gram conversion mapping (UNIT_TO_GRAMS), input validation for negative quantities or zero servings, and calculated the fat percentage as the remainder from 100% so the breakdown always adds up properly.

* merging everyone's work on GitHub
since we worked on separate branches and edited overlapping files (such as app.py, templates/index.html, templates/results.html, and templates/recipe_new.html), integrating the recommendation engine, the add/show recipe features, and the templates caused mismatches in route parameters and template context variables. We fixed this by merging step by step, aligning the form field names and context variables across the Python files and Jinja2 templates, and running the unit tests after merging.

* setting up the environment
running the FastAPI server and the unit tests required installing multiple dependencies (fastapi, uvicorn, jinja2, python-multipart) inside a virtual environment. To avoid setup errors on different machines, we added a Makefile with simple commands (make venv, make install, make run, make test) to standardize running the app and tests.
