from pathlib import Path
import sqlite3
import json
import sys

DB_PATH = Path(__file__).resolve().parent/"data"/"app.db"
recipes_path = Path(__file__).resolve().parent/"data"/"recipes.json"
ingredients_path = Path(__file__).resolve().parent/"data"/"ingredients.json"

def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
	db_path.parent.mkdir(parents=True, exist_ok=True)
	conn = sqlite3.connect(db_path)
	#query results will be sqlite3.Row objects
	conn.row_factory = sqlite3.Row
	conn.execute("PRAGMA foreign_keys = ON;")
	return conn

def create_tables() -> None:
	conn = get_connection()
	try:
		with conn:
			conn.executescript("""
				CREATE TABLE IF NOT EXISTS ingredients (
					ingredient_id INTEGER PRIMARY KEY AUTOINCREMENT,
					name TEXT NOT NULL UNIQUE,
					kcal INTEGER NOT NULL,
					proteins INTEGER NOT NULL,
					carbohydrates INTEGER NOT NULL,
					fats INTEGER NOT NULL
				);

				CREATE TABLE IF NOT EXISTS recipes (
					recipe_id INTEGER PRIMARY KEY AUTOINCREMENT,
					title TEXT NOT NULL UNIQUE,
					cooking_h INTEGER NOT NULL,
					cooking_min INTEGER NOT NULL,
					servings INTEGER NOT NULL,
					instructions TEXT NOT NULL
				);

				CREATE TABLE IF NOT EXISTS recipe_ingredients (
					recipe_id INTEGER NOT NULL,
					ingredient_id INTEGER NOT NULL,
					quantity REAL NOT NULL,
					unit TEXT NOT NULL,
					sort_order INTEGER NOT NULL DEFAULT 0,
					PRIMARY KEY (recipe_id, ingredient_id),
					-- when recipe is deleted, so are all connections
					FOREIGN KEY (recipe_id) REFERENCES recipes (recipe_id) ON DELETE CASCADE,
					-- referenced ingredient can't be deleted
					FOREIGN KEY (ingredient_id) REFERENCES ingredients (ingredient_id) ON DELETE RESTRICT
				);

				-- speeds up searching after ingredient_id
				CREATE INDEX IF NOT EXISTS idx_recipe_ingredients_ingredient_id
					ON recipe_ingredients (ingredient_id);
			""")
	finally:
		conn.close()

def normalize(ingredient: str) -> str:
	ingredient = ingredient.lower()
	list = ingredient.rsplit()
	size = len(list)
	res = ""
	if size > 0:
		for x in list[:(size - 1)]:
			res = res + x + " "
		res = res + list[size - 1]
	if res == "":
		return " "
	return res

def is_ingredient_valid(i: dict) -> bool:
	#kcal
	if not (("kcal" in i.keys()) and isinstance(i["kcal"], int) and not
		isinstance(i["kcal"], bool) and (i["kcal"] >= 0)):
		return False

	#proteins
	if not (("proteins" in i.keys()) and isinstance(i["proteins"], int) and not
		isinstance(i["proteins"], bool) and (i["proteins"] >= 0)):
		return False

	#carbohydrates
	if not (("carbohydrates" in i.keys()) and isinstance(i["carbohydrates"], int) and not
		isinstance(i["carbohydrates"], bool) and (i["carbohydrates"] >= 0)):
		return False

	#fats
	if not (("fats" in i.keys()) and isinstance(i["fats"], int) and not
		isinstance(i["fats"], bool) and (i["fats"] >= 0)):
		return False

	return True

def is_recipe_valid(r: dict, valid_ingredients: set) -> bool:
	#cookig_h
	if not (("cooking_h" in r.keys()) and isinstance(r["cooking_h"], int) and not
		isinstance(r["cooking_h"], bool) and  (r["cooking_h"] >= 0)):
		return False

	#cooking_min
	if not(("cooking_min" in r.keys()) and isinstance(r["cooking_min"], int) and not
		isinstance(r["cooking_min"], bool) and (r["cooking_min"] >= 0) and
		(r["cooking_h"] + r["cooking_min"] != 0)):
		return False

	#servings
	if not(("servings" in r.keys()) and isinstance(r["servings"], int) and not
		isinstance(r["servings"], bool) and (r["servings"] > 0)):
		return False

	#instructions
	if not (("instructions" in r.keys()) and isinstance(r["instructions"], str)):
		return False

	#ingredients
	if not (("ingredients" in r.keys()) and isinstance(r["ingredients"], list)):
		return False

	ingredients = set()
	accepted_units = ["g", "gram", "grams", "mg", "kg", "ml", "l"]

	for i in r["ingredients"]:
		#checking that all ingredients are dictionaries
		if isinstance(i, dict):

			#checking for all the needed fields
			if not (("name" in i.keys()) and ("quantity" in i.keys()) and
				("unit" in i.keys()) and ("sort_order" in i.keys())):
				return False

			#checking for proper data types
			if not (isinstance(i["quantity"], (int, float)) and not isinstance(i["quantity"], bool) and
				isinstance(i["unit"], str) and isinstance(i["sort_order"], int) and not
				isinstance(i["sort_order"], bool)):
				return False

			#checking that unit has an accepted value
			if normalize(i["unit"]) not in accepted_units:
				return False

 			#checking that the quantity is pozitive
			if i["quantity"] <= 0:
				return False

			#normalizing ingredient names
			if isinstance(i["name"], str):
				i["name"] = normalize(i["name"])
			else:
				return False

			#checking that the ingredients exist
			if (i["name"] not in valid_ingredients) or i["name"] == " ":
				return False

			#no repeating ingredients
			if i["name"] in ingredients:
				return False
			else:
				ingredients.add(i["name"])

		else:
			return False

	return True

def map_ingredients() -> dict:
	ingredient_key = {}
	conn = get_connection()
	try:
		with conn:
			cursor = conn.execute("SELECT name, ingredient_id FROM ingredients ORDER BY ingredient_id")
			for name, ingredient_id in cursor:
				ingredient_key.update({normalize(name): ingredient_id})
	finally:
		conn.close()

	return ingredient_key

def map_recipes() -> dict:
	recipe_key = {}
	conn = get_connection()
	try:
		with conn:
			cursor = conn.execute("SELECT title, recipe_id FROM recipes ORDER BY recipe_id")
			for title, recipe_id in cursor:
				recipe_key.update({normalize(title): recipe_id})
	finally:
		conn.close()

	return recipe_key

#creating the initial database
if __name__ == "__main__":
	#initializing the database
	create_tables()

	#turning the .json files into lists of dictionaries
	with open(ingredients_path, mode="r", encoding="utf-8") as read_ingredients:
		i_data = json.load(read_ingredients)

	with open(recipes_path, mode="r", encoding="utf-8") as read_recipes:
		r_data = json.load(read_recipes)

	#normalizing ingredients
	pos = 0;
	valid_ingredients = set()
	wrong_pos = set()

	#checking that i_data is a list
	if isinstance(i_data, list):
		for i in i_data:
			#checking that i is a dictionary
			if isinstance(i, dict):
				if is_ingredient_valid(i):
					#name
					if ("name" in i.keys()) and isinstance(i["name"], str):
						#normalizing names
						i["name"] = normalize(i["name"])

						#no duplicates
						if i["name"] not in valid_ingredients and i["name"] != " ":
							valid_ingredients.add(i["name"])
							pos += 1
							continue
			wrong_pos.add(pos)
			pos += 1
	else:
		sys.exit("The data/ingredients.json file doesn't have the right format")


	for i in sorted(wrong_pos, reverse=True):
		i_data.pop(i)

	#normalizing recipes
	pos = 0
	valid_recipes = set()
	wrong_pos = set()

	#checking that r_data is a list
	if isinstance(r_data, list):
		for r in r_data:
			#checking that r is a dictionary
			if isinstance(r, dict):
				if is_recipe_valid(r, valid_ingredients):
					#no repeating titles
					if ("title" in r.keys()) and isinstance(r["title"], str):
						title = normalize(r["title"])
						if (title != " ") and (title not in valid_recipes):
							valid_recipes.add(title)
							pos += 1
							continue
			wrong_pos.add(pos)
			pos += 1
	else:
		sys.exit("The data/recipes.json file doesn't have the right format")


	for i in sorted(wrong_pos, reverse=True):
		r_data.pop(i)

	#populating the database
	conn = get_connection()

	try:
		with conn:
			#populating the ingredients table
			for i in i_data:
				conn.execute("""
					INSERT OR IGNORE INTO ingredients (name, kcal, proteins, carbohydrates, fats)
					VALUES (?, ?, ?, ?, ?)
					""",
					(i["name"], i["kcal"], i["proteins"], i["carbohydrates"], i["fats"],),
				)

			#populating the recipes table
			for r in r_data:
				conn.execute("""
					INSERT OR IGNORE INTO recipes (title, cooking_h, cooking_min, servings, instructions)
					VALUES (?, ?, ?, ?, ?)
					""",
					(r["title"], r["cooking_h"], r["cooking_min"], r["servings"], r["instructions"],),
				)
	finally:
		conn.close()

	#mapping ingredients
	ingredient_key = map_ingredients()

	#mapping recipes
	recipe_key = map_recipes()

	conn = get_connection()
	try:
		with conn:
			#populating recipe_ingredients table
			for r in r_data:
				rec_id = recipe_key.get(normalize(r["title"]))
				for i in r["ingredients"]:
					ing_id = ingredient_key.get(normalize(i["name"]))
					conn.execute("""
						INSERT OR IGNORE INTO recipe_ingredients (recipe_id, ingredient_id, quantity, unit, sort_order)
						VALUES (?, ?, ?, ?, ?)
						""",
						(rec_id, ing_id, i["quantity"], i["unit"], i["sort_order"])
					)
	finally:
		conn.close()
