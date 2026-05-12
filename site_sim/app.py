"""
IMDb Mock Website - Flask Application
A fully functional mock of IMDb for testing and development purposes.
"""

import os
import json
import sqlite3
import hashlib
from datetime import datetime
from functools import wraps

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, jsonify, abort, g
)
from werkzeug.security import generate_password_hash, check_password_hash

# ---------------------------------------------------------------------------
# App Configuration
# ---------------------------------------------------------------------------

app = Flask(
    __name__,
    template_folder='templates',
    static_folder='static'
)
app.secret_key = 'imdb-mock-secret-key-2024'

DATABASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'imdb_mock.db')
PER_PAGE = 25

# ---------------------------------------------------------------------------
# Database Helpers
# ---------------------------------------------------------------------------


def get_db():
    """Get a database connection for the current request."""
    if 'db' not in g:
        os.makedirs(os.path.dirname(DATABASE), exist_ok=True)
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


@app.teardown_appcontext
def close_db(exception):
    """Close the database connection at the end of each request."""
    db = g.pop('db', None)
    if db is not None:
        db.close()


def query_db(query, args=(), one=False):
    """Execute a query and return results as list of Row objects."""
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv


def execute_db(query, args=()):
    """Execute a write query and commit."""
    db = get_db()
    cur = db.execute(query, args)
    db.commit()
    return cur.lastrowid


def init_db():
    """Initialize the database schema if tables don't exist."""
    db = get_db()
    db.executescript('''
        CREATE TABLE IF NOT EXISTS movies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            imdb_id TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            year INTEGER,
            rating REAL,
            num_votes INTEGER DEFAULT 0,
            duration_minutes INTEGER,
            mpaa_rating TEXT,
            plot_summary TEXT,
            poster_url TEXT,
            popularity_rank INTEGER,
            metascore INTEGER,
            release_date TEXT,
            country TEXT,
            language TEXT,
            budget TEXT,
            worldwide_gross TEXT,
            tagline TEXT
        );

        CREATE TABLE IF NOT EXISTS genres (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS movie_genres (
            movie_id INTEGER,
            genre_id INTEGER,
            PRIMARY KEY (movie_id, genre_id),
            FOREIGN KEY (movie_id) REFERENCES movies(id),
            FOREIGN KEY (genre_id) REFERENCES genres(id)
        );

        CREATE TABLE IF NOT EXISTS persons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            imdb_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            birth_date TEXT,
            birth_place TEXT,
            bio TEXT,
            photo_url TEXT,
            known_for_department TEXT
        );

        CREATE TABLE IF NOT EXISTS movie_cast (
            movie_id INTEGER,
            person_id INTEGER,
            character_name TEXT,
            billing_order INTEGER,
            FOREIGN KEY (movie_id) REFERENCES movies(id),
            FOREIGN KEY (person_id) REFERENCES persons(id)
        );

        CREATE TABLE IF NOT EXISTS movie_crew (
            movie_id INTEGER,
            person_id INTEGER,
            role TEXT,
            FOREIGN KEY (movie_id) REFERENCES movies(id),
            FOREIGN KEY (person_id) REFERENCES persons(id)
        );

        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            movie_id INTEGER,
            user_name TEXT,
            rating INTEGER,
            title TEXT,
            content TEXT,
            date TEXT,
            helpful_count INTEGER DEFAULT 0,
            total_votes INTEGER DEFAULT 0,
            spoiler INTEGER DEFAULT 0,
            FOREIGN KEY (movie_id) REFERENCES movies(id)
        );

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            watchlist_json TEXT DEFAULT '[]',
            created_at TEXT
        );

        CREATE TABLE IF NOT EXISTS featured_lists (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            movie_ids_json TEXT DEFAULT '[]'
        );
    ''')
    db.commit()


def seed_db():
    """Seed the database with sample data if it's empty."""
    db = get_db()
    count = db.execute("SELECT COUNT(*) FROM movies").fetchone()[0]
    if count > 0:
        return

    # Seed genres
    genres = [
        'Action', 'Adventure', 'Animation', 'Biography', 'Comedy',
        'Crime', 'Documentary', 'Drama', 'Family', 'Fantasy',
        'Film-Noir', 'History', 'Horror', 'Music', 'Musical',
        'Mystery', 'Romance', 'Sci-Fi', 'Sport', 'Thriller', 'War', 'Western'
    ]
    for genre_name in genres:
        db.execute("INSERT OR IGNORE INTO genres (name) VALUES (?)", (genre_name,))

    # Seed sample movies
    movies_data = [
        ('tt0111161', 'The Shawshank Redemption', 1994, 9.3, 2800000, 142, 'R',
         'Two imprisoned men bond over a number of years, finding solace and eventual redemption through acts of common decency.',
         '/static/images/posters/shawshank.jpg', 1, 82, '1994-09-23', 'USA', 'English', '$25,000,000', '$58,300,000',
         'Fear can hold you prisoner. Hope can set you free.'),
        ('tt0068646', 'The Godfather', 1972, 9.2, 1900000, 175, 'R',
         'The aging patriarch of an organized crime dynasty in postwar New York City transfers control of his clandestine empire to his reluctant youngest son.',
         '/static/images/posters/godfather.jpg', 2, 100, '1972-03-24', 'USA', 'English', '$6,000,000', '$287,000,000',
         'An offer you can\'t refuse.'),
        ('tt0468569', 'The Dark Knight', 2008, 9.0, 2700000, 152, 'PG-13',
         'When the menace known as the Joker wreaks havoc and chaos on the people of Gotham, Batman must accept one of the greatest psychological and physical tests of his ability to fight injustice.',
         '/static/images/posters/dark_knight.jpg', 3, 84, '2008-07-18', 'USA', 'English', '$185,000,000', '$1,006,000,000',
         'Why so serious?'),
        ('tt0071562', 'The Godfather Part II', 1974, 9.0, 1300000, 202, 'R',
         'The early life and career of Vito Corleone in 1920s New York City is portrayed, while his son, Michael, expands and tightens his grip on the family crime syndicate.',
         '/static/images/posters/godfather2.jpg', 4, 90, '1974-12-20', 'USA', 'English', '$13,000,000', '$93,000,000',
         'The saga continues.'),
        ('tt0050083', '12 Angry Men', 1957, 9.0, 820000, 96, 'Approved',
         'The jury in a New York City murder trial is frustrated by a single member whose skeptical caution forces them to more carefully consider the evidence before voting.',
         '/static/images/posters/12angrymen.jpg', 5, 97, '1957-04-10', 'USA', 'English', '$350,000', '$4,360,000',
         'Life is in their hands. Death is on their minds.'),
        ('tt0108052', 'Schindler\'s List', 1993, 9.0, 1400000, 195, 'R',
         'In German-occupied Poland during World War II, industrialist Oskar Schindler gradually becomes concerned for his Jewish workforce after witnessing their persecution by the Nazis.',
         '/static/images/posters/schindlers_list.jpg', 6, 95, '1993-12-15', 'USA', 'English', '$22,000,000', '$322,000,000',
         'Whoever saves one life, saves the world entire.'),
        ('tt0167260', 'The Lord of the Rings: The Return of the King', 2003, 9.0, 1900000, 201, 'PG-13',
         'Gandalf and Aragorn lead the World of Men against Sauron\'s army to draw his gaze from Frodo and Sam as they approach Mount Doom with the One Ring.',
         '/static/images/posters/lotr_rotk.jpg', 7, 94, '2003-12-17', 'USA', 'English', '$94,000,000', '$1,146,000,000',
         'The eye of the enemy is moving.'),
        ('tt0110912', 'Pulp Fiction', 1994, 8.9, 2100000, 154, 'R',
         'The lives of two mob hitmen, a boxer, a gangster and his wife, and a pair of diner bandits intertwine in four tales of violence and redemption.',
         '/static/images/posters/pulp_fiction.jpg', 8, 95, '1994-10-14', 'USA', 'English', '$8,000,000', '$214,000,000',
         'You won\'t know the facts until you\'ve seen the fiction.'),
        ('tt0120737', 'The Lord of the Rings: The Fellowship of the Ring', 2001, 8.8, 1900000, 178, 'PG-13',
         'A meek Hobbit from the Shire and eight companions set out on a journey to destroy the powerful One Ring and save Middle-earth from the Dark Lord Sauron.',
         '/static/images/posters/lotr_fotr.jpg', 9, 92, '2001-12-19', 'USA', 'English', '$93,000,000', '$898,000,000',
         'One ring to rule them all.'),
        ('tt0137523', 'Fight Club', 1999, 8.8, 2200000, 139, 'R',
         'An insomniac office worker and a devil-may-care soap maker form an underground fight club that evolves into much more.',
         '/static/images/posters/fight_club.jpg', 10, 66, '1999-10-15', 'USA', 'English', '$63,000,000', '$101,000,000',
         'Mischief. Mayhem. Soap.'),
        ('tt0109830', 'Forrest Gump', 1994, 8.8, 2100000, 142, 'PG-13',
         'The presidencies of Kennedy and Johnson, the Vietnam War, the Watergate scandal and other historical events unfold from the perspective of an Alabama man with an IQ of 75.',
         '/static/images/posters/forrest_gump.jpg', 11, 82, '1994-07-06', 'USA', 'English', '$55,000,000', '$678,000,000',
         'Life is like a box of chocolates.'),
        ('tt0080684', 'Star Wars: Episode V - The Empire Strikes Back', 1980, 8.7, 1300000, 124, 'PG',
         'After the Rebels are brutally overpowered by the Empire on the ice planet Hoth, Luke Skywalker begins Jedi training with Yoda, while his friends are pursued across the galaxy by Darth Vader.',
         '/static/images/posters/empire_strikes_back.jpg', 12, 82, '1980-05-21', 'USA', 'English', '$18,000,000', '$549,000,000',
         'The adventure continues.'),
        ('tt0167261', 'The Lord of the Rings: The Two Towers', 2002, 8.8, 1700000, 179, 'PG-13',
         'While Frodo and Sam edge closer to Mordor with the help of the shifty Gollum, the divided fellowship makes a stand against Sauron\'s new ally, Saruman, and his hordes of Isengard.',
         '/static/images/posters/lotr_tt.jpg', 13, 87, '2002-12-18', 'USA', 'English', '$94,000,000', '$947,000,000',
         'The fellowship is broken.'),
        ('tt1375666', 'Inception', 2010, 8.8, 2400000, 148, 'PG-13',
         'A thief who steals corporate secrets through the use of dream-sharing technology is given the inverse task of planting an idea into the mind of a C.E.O.',
         '/static/images/posters/inception.jpg', 14, 74, '2010-07-16', 'USA', 'English', '$160,000,000', '$836,000,000',
         'Your mind is the scene of the crime.'),
        ('tt0133093', 'The Matrix', 1999, 8.7, 1900000, 136, 'R',
         'When a beautiful stranger leads computer hacker Neo to a forbidding underworld, he discovers the shocking truth--the life he knows is the elaborate deception of an evil cyber-intelligence.',
         '/static/images/posters/matrix.jpg', 15, 73, '1999-03-31', 'USA', 'English', '$63,000,000', '$467,000,000',
         'Welcome to the real world.'),
        ('tt0099685', 'Goodfellas', 1990, 8.7, 1200000, 146, 'R',
         'The story of Henry Hill and his life in the mob, covering his relationship with his wife Karen Hill and his mob partners Jimmy Conway and Tommy DeVito in the Italian-American crime syndicate.',
         '/static/images/posters/goodfellas.jpg', 16, 90, '1990-09-19', 'USA', 'English', '$25,000,000', '$46,800,000',
         'As far back as I can remember, I always wanted to be a gangster.'),
        ('tt0076759', 'Star Wars: Episode IV - A New Hope', 1977, 8.6, 1400000, 121, 'PG',
         'Luke Skywalker joins forces with a Jedi Knight, a cocky pilot, a Wookiee and two droids to save the galaxy from the Empire\'s world-destroying battle station.',
         '/static/images/posters/star_wars.jpg', 17, 90, '1977-05-25', 'USA', 'English', '$11,000,000', '$775,000,000',
         'A long time ago in a galaxy far, far away...'),
        ('tt0114369', 'Se7en', 1995, 8.6, 1700000, 127, 'R',
         'Two detectives, a rookie and a veteran, hunt a serial killer who uses the seven deadly sins as his motives.',
         '/static/images/posters/se7en.jpg', 18, 65, '1995-09-22', 'USA', 'English', '$33,000,000', '$327,000,000',
         'Seven deadly sins. Seven ways to die.'),
        ('tt0102926', 'The Silence of the Lambs', 1991, 8.6, 1500000, 118, 'R',
         'A young F.B.I. cadet must receive the help of an incarcerated and manipulative cannibal killer to help catch another serial killer.',
         '/static/images/posters/silence_lambs.jpg', 19, 85, '1991-02-14', 'USA', 'English', '$19,000,000', '$272,000,000',
         'To enter the mind of a killer she must challenge the mind of a madman.'),
        ('tt0038650', 'It\'s a Wonderful Life', 1946, 8.6, 480000, 130, 'PG',
         'An angel is sent from Heaven to help a desperately frustrated businessman by showing him what life would have been like if he had never existed.',
         '/static/images/posters/wonderful_life.jpg', 20, 89, '1946-12-20', 'USA', 'English', '$3,180,000', '$6,300,000',
         'It\'s a wonderful life.'),
        ('tt0816692', 'Interstellar', 2014, 8.7, 1900000, 169, 'PG-13',
         'A team of explorers travel through a wormhole in space in an attempt to ensure humanity\'s survival.',
         '/static/images/posters/interstellar.jpg', 21, 74, '2014-11-07', 'USA', 'English', '$165,000,000', '$701,000,000',
         'Mankind was born on Earth. It was never meant to die here.'),
        ('tt6751668', 'Parasite', 2019, 8.5, 870000, 132, 'R',
         'Greed and class discrimination threaten the newly formed symbiotic relationship between the wealthy Park family and the destitute Kim clan.',
         '/static/images/posters/parasite.jpg', 22, 96, '2019-05-30', 'South Korea', 'Korean', '$11,400,000', '$263,000,000',
         'Act like you own the place.'),
        ('tt0245429', 'Spirited Away', 2001, 8.6, 790000, 125, 'PG',
         'During her family\'s move to the suburbs, a sullen 10-year-old girl wanders into a world ruled by gods, witches, and spirits, where humans are changed into beasts.',
         '/static/images/posters/spirited_away.jpg', 23, 96, '2001-07-20', 'Japan', 'Japanese', '$19,000,000', '$395,000,000',
         'The tunnel led Chihiro to a mysterious town.'),
        ('tt0120815', 'Saving Private Ryan', 1998, 8.6, 1400000, 169, 'R',
         'Following the Normandy Landings, a group of U.S. soldiers go behind enemy lines to retrieve a paratrooper whose brothers have been killed in action.',
         '/static/images/posters/saving_private_ryan.jpg', 24, 91, '1998-07-24', 'USA', 'English', '$70,000,000', '$482,000,000',
         'The mission is a man.'),
        ('tt0120689', 'The Green Mile', 1999, 8.6, 1300000, 189, 'R',
         'The lives of guards on Death Row are affected by one of their charges: a black man accused of child murder and rape, yet who has a mysterious gift.',
         '/static/images/posters/green_mile.jpg', 25, 61, '1999-12-10', 'USA', 'English', '$60,000,000', '$286,000,000',
         'Miracles do happen.'),
    ]

    for movie in movies_data:
        db.execute('''
            INSERT INTO movies (imdb_id, title, year, rating, num_votes, duration_minutes,
                mpaa_rating, plot_summary, poster_url, popularity_rank, metascore,
                release_date, country, language, budget, worldwide_gross, tagline)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', movie)

    # Assign genres to movies
    genre_map = {
        'tt0111161': ['Drama'],
        'tt0068646': ['Crime', 'Drama'],
        'tt0468569': ['Action', 'Crime', 'Drama', 'Thriller'],
        'tt0071562': ['Crime', 'Drama'],
        'tt0050083': ['Crime', 'Drama'],
        'tt0108052': ['Biography', 'Drama', 'History'],
        'tt0167260': ['Action', 'Adventure', 'Drama', 'Fantasy'],
        'tt0110912': ['Crime', 'Drama'],
        'tt0120737': ['Action', 'Adventure', 'Drama', 'Fantasy'],
        'tt0137523': ['Drama'],
        'tt0109830': ['Drama', 'Romance'],
        'tt0080684': ['Action', 'Adventure', 'Fantasy', 'Sci-Fi'],
        'tt0167261': ['Action', 'Adventure', 'Drama', 'Fantasy'],
        'tt1375666': ['Action', 'Adventure', 'Sci-Fi', 'Thriller'],
        'tt0133093': ['Action', 'Sci-Fi'],
        'tt0099685': ['Biography', 'Crime', 'Drama'],
        'tt0076759': ['Action', 'Adventure', 'Fantasy', 'Sci-Fi'],
        'tt0114369': ['Crime', 'Drama', 'Mystery', 'Thriller'],
        'tt0102926': ['Crime', 'Drama', 'Thriller'],
        'tt0038650': ['Drama', 'Family', 'Fantasy'],
        'tt0816692': ['Adventure', 'Drama', 'Sci-Fi'],
        'tt6751668': ['Comedy', 'Drama', 'Thriller'],
        'tt0245429': ['Animation', 'Adventure', 'Family', 'Fantasy'],
        'tt0120815': ['Drama', 'War'],
        'tt0120689': ['Crime', 'Drama', 'Fantasy', 'Mystery'],
    }

    for imdb_id, genre_names in genre_map.items():
        movie_row = db.execute("SELECT id FROM movies WHERE imdb_id = ?", (imdb_id,)).fetchone()
        if movie_row:
            for gname in genre_names:
                genre_row = db.execute("SELECT id FROM genres WHERE name = ?", (gname,)).fetchone()
                if genre_row:
                    db.execute("INSERT OR IGNORE INTO movie_genres (movie_id, genre_id) VALUES (?, ?)",
                               (movie_row['id'], genre_row['id']))

    # Seed persons
    persons_data = [
        ('nm0000151', 'Morgan Freeman', '1937-06-01', 'Memphis, Tennessee, USA',
         'Morgan Freeman is an acclaimed American actor known for his distinctive voice and a wide range of roles.',
         '/static/images/persons/morgan_freeman.jpg', 'Acting'),
        ('nm0000209', 'Tim Robbins', '1958-10-16', 'West Covina, California, USA',
         'Tim Robbins is an American actor and filmmaker known for his roles in dramatic films.',
         '/static/images/persons/tim_robbins.jpg', 'Acting'),
        ('nm0000338', 'Frank Darabont', '1959-01-28', 'Montbeliard, France',
         'Frank Darabont is a Hungarian-American film director and screenwriter.',
         '/static/images/persons/frank_darabont.jpg', 'Directing'),
        ('nm0000008', 'Marlon Brando', '1924-04-03', 'Omaha, Nebraska, USA',
         'Marlon Brando is widely considered the greatest movie actor of all time.',
         '/static/images/persons/marlon_brando.jpg', 'Acting'),
        ('nm0000199', 'Al Pacino', '1940-04-25', 'New York City, New York, USA',
         'Alfredo James Pacino is an American actor and filmmaker known for his iconic roles.',
         '/static/images/persons/al_pacino.jpg', 'Acting'),
        ('nm0000229', 'Francis Ford Coppola', '1939-04-07', 'Detroit, Michigan, USA',
         'Francis Ford Coppola is an American film director and screenwriter.',
         '/static/images/persons/francis_ford_coppola.jpg', 'Directing'),
        ('nm0000288', 'Christian Bale', '1974-01-30', 'Haverfordwest, Pembrokeshire, Wales, UK',
         'Christian Bale is a British actor known for his versatility and intense method acting.',
         '/static/images/persons/christian_bale.jpg', 'Acting'),
        ('nm0634240', 'Christopher Nolan', '1970-07-30', 'London, England, UK',
         'Christopher Nolan is a British-American film director known for cerebral, often nonlinear storytelling.',
         '/static/images/persons/christopher_nolan.jpg', 'Directing'),
        ('nm0005132', 'Heath Ledger', '1979-04-04', 'Perth, Western Australia, Australia',
         'Heath Ledger was an Australian actor and director known for his powerful performances.',
         '/static/images/persons/heath_ledger.jpg', 'Acting'),
        ('nm0000233', 'Quentin Tarantino', '1963-03-27', 'Knoxville, Tennessee, USA',
         'Quentin Tarantino is an American film director, writer, and actor known for his stylized violence and sharp dialogue.',
         '/static/images/persons/quentin_tarantino.jpg', 'Directing'),
        ('nm0000237', 'John Travolta', '1954-02-18', 'Englewood, New Jersey, USA',
         'John Travolta is an American actor and singer.',
         '/static/images/persons/john_travolta.jpg', 'Acting'),
        ('nm0000168', 'Samuel L. Jackson', '1948-12-21', 'Washington, D.C., USA',
         'Samuel L. Jackson is one of the most prolific actors in Hollywood history.',
         '/static/images/persons/samuel_jackson.jpg', 'Acting'),
        ('nm0000138', 'Leonardo DiCaprio', '1974-11-11', 'Hollywood, California, USA',
         'Leonardo DiCaprio is an American actor and film producer known for his roles in biopics and period films.',
         '/static/images/persons/leonardo_dicaprio.jpg', 'Acting'),
        ('nm0000206', 'Keanu Reeves', '1964-09-02', 'Beirut, Lebanon',
         'Keanu Reeves is a Canadian actor known for his roles in action and science fiction films.',
         '/static/images/persons/keanu_reeves.jpg', 'Acting'),
        ('nm0000184', 'Tom Hanks', '1956-07-09', 'Concord, California, USA',
         'Tom Hanks is an American actor and filmmaker known for his comedic and dramatic roles.',
         '/static/images/persons/tom_hanks.jpg', 'Acting'),
        ('nm0000229b', 'Steven Spielberg', '1946-12-18', 'Cincinnati, Ohio, USA',
         'Steven Spielberg is an American filmmaker considered one of the founding pioneers of the New Hollywood era.',
         '/static/images/persons/steven_spielberg.jpg', 'Directing'),
    ]

    for person in persons_data:
        db.execute('''
            INSERT OR IGNORE INTO persons (imdb_id, name, birth_date, birth_place, bio, photo_url, known_for_department)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', person)

    # Seed cast and crew
    cast_data = [
        # Shawshank Redemption
        ('tt0111161', 'nm0000209', 'Andy Dufresne', 1),
        ('tt0111161', 'nm0000151', 'Ellis Boyd "Red" Redding', 2),
        # The Godfather
        ('tt0068646', 'nm0000008', 'Don Vito Corleone', 1),
        ('tt0068646', 'nm0000199', 'Michael Corleone', 2),
        # The Dark Knight
        ('tt0468569', 'nm0000288', 'Bruce Wayne / Batman', 1),
        ('tt0468569', 'nm0005132', 'The Joker', 2),
        # Pulp Fiction
        ('tt0110912', 'nm0000237', 'Vincent Vega', 1),
        ('tt0110912', 'nm0000168', 'Jules Winnfield', 2),
        # Inception
        ('tt1375666', 'nm0000138', 'Dom Cobb', 1),
        # The Matrix
        ('tt0133093', 'nm0000206', 'Neo', 1),
        # Forrest Gump
        ('tt0109830', 'nm0000184', 'Forrest Gump', 1),
    ]

    for imdb_movie, imdb_person, character, order in cast_data:
        movie_row = db.execute("SELECT id FROM movies WHERE imdb_id = ?", (imdb_movie,)).fetchone()
        person_row = db.execute("SELECT id FROM persons WHERE imdb_id = ?", (imdb_person,)).fetchone()
        if movie_row and person_row:
            db.execute("INSERT INTO movie_cast (movie_id, person_id, character_name, billing_order) VALUES (?, ?, ?, ?)",
                       (movie_row['id'], person_row['id'], character, order))

    crew_data = [
        ('tt0111161', 'nm0000338', 'Director'),
        ('tt0068646', 'nm0000229', 'Director'),
        ('tt0071562', 'nm0000229', 'Director'),
        ('tt0468569', 'nm0634240', 'Director'),
        ('tt0110912', 'nm0000233', 'Director'),
        ('tt1375666', 'nm0634240', 'Director'),
        ('tt0816692', 'nm0634240', 'Director'),
    ]

    for imdb_movie, imdb_person, role in crew_data:
        movie_row = db.execute("SELECT id FROM movies WHERE imdb_id = ?", (imdb_movie,)).fetchone()
        person_row = db.execute("SELECT id FROM persons WHERE imdb_id = ?", (imdb_person,)).fetchone()
        if movie_row and person_row:
            db.execute("INSERT INTO movie_crew (movie_id, person_id, role) VALUES (?, ?, ?)",
                       (movie_row['id'], person_row['id'], role))

    # Seed reviews
    reviews_data = [
        ('tt0111161', 'MovieFan2024', 10, 'A Masterpiece of Cinema',
         'This is simply one of the greatest films ever made. The storytelling, acting, and direction are all flawless. Tim Robbins and Morgan Freeman deliver career-defining performances.',
         '2024-01-15', 245, 260, 0),
        ('tt0111161', 'CinematicExplorer', 9, 'Timeless and Powerful',
         'A beautiful story about hope and friendship in the darkest of places. Every viewing reveals something new.',
         '2024-02-20', 189, 200, 0),
        ('tt0068646', 'FilmScholar', 10, 'The Greatest Film Ever Made',
         'Coppola and Brando created something truly magnificent. The film transcends the gangster genre to become a profound exploration of the American dream.',
         '2023-11-05', 312, 330, 0),
        ('tt0468569', 'DarkKnightFan', 10, 'Heath Ledger is Unforgettable',
         'Heath Ledger\'s Joker is the greatest villain performance in cinema history. This film elevated the superhero genre to art.',
         '2024-03-10', 456, 480, 0),
        ('tt0468569', 'ActionMovieLover', 8, 'Intense and Thrilling',
         'A relentless ride from start to finish. Nolan crafted an incredible crime thriller that happens to feature a man in a bat suit.',
         '2024-04-01', 134, 150, 0),
        ('tt1375666', 'SciFiNerd', 9, 'Mind-Bending Brilliance',
         'Nolan pushes the boundaries of storytelling in ways that challenge and reward the audience. A film that demands multiple viewings.',
         '2024-01-28', 267, 290, 0),
    ]

    for review in reviews_data:
        movie_row = db.execute("SELECT id FROM movies WHERE imdb_id = ?", (review[0],)).fetchone()
        if movie_row:
            db.execute('''
                INSERT INTO reviews (movie_id, user_name, rating, title, content, date, helpful_count, total_votes, spoiler)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (movie_row['id'], review[1], review[2], review[3], review[4], review[5], review[6], review[7], review[8]))

    # Seed featured lists
    movie_ids = [row['id'] for row in db.execute("SELECT id FROM movies ORDER BY popularity_rank LIMIT 10").fetchall()]
    db.execute('''
        INSERT INTO featured_lists (name, description, movie_ids_json)
        VALUES (?, ?, ?)
    ''', ('Top Picks', 'Our top recommended movies', json.dumps(movie_ids)))

    trending_ids = [row['id'] for row in db.execute("SELECT id FROM movies ORDER BY num_votes DESC LIMIT 8").fetchall()]
    db.execute('''
        INSERT INTO featured_lists (name, description, movie_ids_json)
        VALUES (?, ?, ?)
    ''', ('Trending Now', 'Most popular movies right now', json.dumps(trending_ids)))

    # Seed a test user
    db.execute('''
        INSERT OR IGNORE INTO users (username, email, password_hash, watchlist_json, created_at)
        VALUES (?, ?, ?, ?, ?)
    ''', ('testuser', 'test@example.com', generate_password_hash('password123'), '[]', datetime.now().isoformat()))

    db.commit()


# ---------------------------------------------------------------------------
# Auth Helpers
# ---------------------------------------------------------------------------


def login_required(f):
    """Decorator to require login for a route."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            flash('Please sign in to access this page.', 'error')
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function


def get_current_user():
    """Get the current logged-in user from the database."""
    if 'user' not in session:
        return None
    user = query_db("SELECT * FROM users WHERE id = ?", (session['user']['id'],), one=True)
    return user


# ---------------------------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------------------------


def get_movie_by_imdb_id(imdb_id):
    """Get a movie by its IMDb ID, auto-creating a fallback if not found."""
    movie = query_db("SELECT * FROM movies WHERE imdb_id = ?", (imdb_id,), one=True)
    if movie is None:
        # Auto-create fallback for missing movie IDs
        execute_db('''
            INSERT INTO movies (imdb_id, title, year, rating, num_votes, duration_minutes,
                mpaa_rating, plot_summary, poster_url, popularity_rank)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (imdb_id, f'Movie {imdb_id}', 2024, 0.0, 0, 0, 'NR',
              'No plot summary available.', '', 9999))
        movie = query_db("SELECT * FROM movies WHERE imdb_id = ?", (imdb_id,), one=True)
    return movie


def get_movie_genres(movie_id):
    """Get all genres for a movie."""
    return query_db('''
        SELECT g.name FROM genres g
        JOIN movie_genres mg ON g.id = mg.genre_id
        WHERE mg.movie_id = ?
    ''', (movie_id,))


def get_movie_cast(movie_id, limit=None):
    """Get cast for a movie, ordered by billing."""
    query = '''
        SELECT p.*, mc.character_name, mc.billing_order
        FROM persons p
        JOIN movie_cast mc ON p.id = mc.person_id
        WHERE mc.movie_id = ?
        ORDER BY mc.billing_order
    '''
    if limit:
        query += f' LIMIT {int(limit)}'
    return query_db(query, (movie_id,))


def get_movie_crew(movie_id):
    """Get crew for a movie."""
    return query_db('''
        SELECT p.*, mcr.role
        FROM persons p
        JOIN movie_crew mcr ON p.id = mcr.person_id
        WHERE mcr.movie_id = ?
        ORDER BY mcr.role
    ''', (movie_id,))


def get_movie_reviews(movie_id, sort='date', limit=None, offset=0):
    """Get reviews for a movie with sort options."""
    sort_map = {
        'date': 'date DESC',
        'rating_desc': 'rating DESC',
        'rating_asc': 'rating ASC',
        'helpful': 'helpful_count DESC',
    }
    order = sort_map.get(sort, 'date DESC')
    query = f'SELECT * FROM reviews WHERE movie_id = ? ORDER BY {order}'
    if limit:
        query += f' LIMIT {int(limit)} OFFSET {int(offset)}'
    return query_db(query, (movie_id,))


def get_person_filmography(person_id):
    """Get filmography for a person (acting and crew roles)."""
    acting = query_db('''
        SELECT m.*, mc.character_name
        FROM movies m
        JOIN movie_cast mc ON m.id = mc.movie_id
        WHERE mc.person_id = ?
        ORDER BY m.year DESC
    ''', (person_id,))

    crew_roles = query_db('''
        SELECT m.*, mcr.role
        FROM movies m
        JOIN movie_crew mcr ON m.id = mcr.movie_id
        WHERE mcr.person_id = ?
        ORDER BY m.year DESC
    ''', (person_id,))

    return acting, crew_roles


def format_number(n):
    """Format a number with K/M suffixes."""
    if n is None:
        return '0'
    if n >= 1000000:
        return f'{n/1000000:.1f}M'
    if n >= 1000:
        return f'{n/1000:.0f}K'
    return str(n)


def get_user_watchlist_ids():
    """Get the current user's watchlist IMDb IDs."""
    if 'user' not in session:
        return []
    user = query_db("SELECT watchlist_json FROM users WHERE id = ?",
                    (session['user']['id'],), one=True)
    if user and user['watchlist_json']:
        try:
            return json.loads(user['watchlist_json'])
        except (json.JSONDecodeError, TypeError):
            return []
    return []


# Register template helpers
app.jinja_env.globals['format_number'] = format_number


# ---------------------------------------------------------------------------
# Initialize DB on first request
# ---------------------------------------------------------------------------

@app.before_request
def before_request():
    """Ensure the database is initialized."""
    if not hasattr(app, '_db_initialized'):
        init_db()
        seed_db()
        app._db_initialized = True


# ---------------------------------------------------------------------------
# Public Routes
# ---------------------------------------------------------------------------


@app.route('/')
def index():
    """Homepage with featured movie carousel, trending movies, featured today."""
    # Featured movies (top rated)
    featured_movies = query_db('''
        SELECT * FROM movies ORDER BY popularity_rank ASC LIMIT 6
    ''')

    # Trending movies
    trending_movies = query_db('''
        SELECT * FROM movies ORDER BY num_votes DESC LIMIT 12
    ''')

    # Featured today (random selection)
    featured_today = query_db('''
        SELECT * FROM movies ORDER BY rating DESC LIMIT 4
    ''')

    # All genres for category tags
    all_genres = query_db("SELECT * FROM genres ORDER BY name")

    return render_template('index.html',
                           featured_movies=featured_movies,
                           trending_movies=trending_movies,
                           featured_today=featured_today,
                           genres=all_genres)


@app.route('/title/<imdb_id>/')
def title_detail(imdb_id):
    """Movie detail page."""
    movie = get_movie_by_imdb_id(imdb_id)
    genres = get_movie_genres(movie['id'])
    cast = get_movie_cast(movie['id'], limit=15)
    crew = get_movie_crew(movie['id'])
    reviews = get_movie_reviews(movie['id'], limit=5)

    # Get directors
    directors = [c for c in crew if c['role'] == 'Director']

    # Check if in watchlist
    watchlist_ids = get_user_watchlist_ids()
    in_watchlist = imdb_id in watchlist_ids

    return render_template('title_detail.html',
                           movie=movie,
                           genres=genres,
                           cast=cast,
                           crew=crew,
                           directors=directors,
                           reviews=reviews,
                           in_watchlist=in_watchlist)


@app.route('/title/<imdb_id>/fullcredits/')
def full_credits(imdb_id):
    """Full cast & crew page."""
    movie = get_movie_by_imdb_id(imdb_id)
    cast = get_movie_cast(movie['id'])
    crew = get_movie_crew(movie['id'])

    # Group crew by role
    crew_by_role = {}
    for member in crew:
        role = member['role']
        if role not in crew_by_role:
            crew_by_role[role] = []
        crew_by_role[role].append(member)

    return render_template('full_credits.html',
                           movie=movie,
                           cast=cast,
                           crew_by_role=crew_by_role)


@app.route('/title/<imdb_id>/reviews/')
def movie_reviews(imdb_id):
    """User reviews page with sort options."""
    movie = get_movie_by_imdb_id(imdb_id)
    sort = request.args.get('sort', 'date')
    page = request.args.get('page', 1, type=int)

    # Get total review count
    total = query_db("SELECT COUNT(*) as cnt FROM reviews WHERE movie_id = ?",
                     (movie['id'],), one=True)['cnt']
    total_pages = max(1, (total + PER_PAGE - 1) // PER_PAGE)
    offset = (page - 1) * PER_PAGE

    reviews = get_movie_reviews(movie['id'], sort=sort, limit=PER_PAGE, offset=offset)

    return render_template('reviews.html',
                           movie=movie,
                           reviews=reviews,
                           sort=sort,
                           page=page,
                           total_pages=total_pages,
                           total_reviews=total)


@app.route('/name/<imdb_id>/')
def person_detail(imdb_id):
    """Person detail page."""
    person = query_db("SELECT * FROM persons WHERE imdb_id = ?", (imdb_id,), one=True)
    if person is None:
        abort(404)

    acting, crew_roles = get_person_filmography(person['id'])

    return render_template('person_detail.html',
                           person=person,
                           acting=acting,
                           crew_roles=crew_roles)


@app.route('/find/')
def search():
    """Search page."""
    q = request.args.get('q', '').strip()
    s = request.args.get('s', 'all')  # tt=titles, nm=people, all=everything
    category = request.args.get('category', 'all')
    page = request.args.get('page', 1, type=int)

    # Map category param to s param
    if category == 'titles':
        s = 'tt'
    elif category == 'people':
        s = 'nm'

    title_results = []
    person_results = []

    if q:
        if s in ('tt', 'all'):
            title_results = query_db('''
                SELECT * FROM movies
                WHERE title LIKE ?
                ORDER BY popularity_rank ASC
                LIMIT ? OFFSET ?
            ''', (f'%{q}%', PER_PAGE, (page - 1) * PER_PAGE))

        if s in ('nm', 'all'):
            person_results = query_db('''
                SELECT * FROM persons
                WHERE name LIKE ?
                ORDER BY name
                LIMIT ? OFFSET ?
            ''', (f'%{q}%', PER_PAGE, (page - 1) * PER_PAGE))

    return render_template('search.html',
                           query=q,
                           search_type=s,
                           title_results=title_results,
                           person_results=person_results,
                           page=page)


@app.route('/chart/top/')
def top_250():
    """Top 250 movies chart."""
    sort = request.args.get('sort', 'rank')
    direction = request.args.get('dir', 'asc')
    page = request.args.get('page', 1, type=int)

    sort_map = {
        'rank': 'popularity_rank',
        'rating': 'rating',
        'votes': 'num_votes',
        'year': 'year',
        'title': 'title',
    }
    sort_col = sort_map.get(sort, 'popularity_rank')
    sort_dir = 'DESC' if direction == 'desc' else 'ASC'

    total = query_db("SELECT COUNT(*) as cnt FROM movies WHERE rating IS NOT NULL", one=True)['cnt']
    total_pages = max(1, (total + PER_PAGE - 1) // PER_PAGE)
    offset = (page - 1) * PER_PAGE

    movies = query_db(f'''
        SELECT * FROM movies
        WHERE rating IS NOT NULL
        ORDER BY {sort_col} {sort_dir}
        LIMIT ? OFFSET ?
    ''', (PER_PAGE, offset))

    return render_template('top_250.html',
                           movies=movies,
                           sort=sort,
                           direction=direction,
                           page=page,
                           total_pages=total_pages)


@app.route('/genre/<genre_name>/')
def genre_page(genre_name):
    """Movies filtered by genre."""
    page = request.args.get('page', 1, type=int)
    sort = request.args.get('sort', 'rating')

    genre = query_db("SELECT * FROM genres WHERE name = ?", (genre_name,), one=True)
    if genre is None:
        # Try case-insensitive
        genre = query_db("SELECT * FROM genres WHERE LOWER(name) = LOWER(?)", (genre_name,), one=True)
    if genre is None:
        abort(404)

    sort_map = {
        'rating': 'rating DESC',
        'year': 'year DESC',
        'votes': 'num_votes DESC',
        'title': 'title ASC',
    }
    order = sort_map.get(sort, 'rating DESC')

    total = query_db('''
        SELECT COUNT(*) as cnt FROM movies m
        JOIN movie_genres mg ON m.id = mg.movie_id
        WHERE mg.genre_id = ?
    ''', (genre['id'],), one=True)['cnt']
    total_pages = max(1, (total + PER_PAGE - 1) // PER_PAGE)
    offset = (page - 1) * PER_PAGE

    movies = query_db(f'''
        SELECT m.* FROM movies m
        JOIN movie_genres mg ON m.id = mg.movie_id
        WHERE mg.genre_id = ?
        ORDER BY {order}
        LIMIT ? OFFSET ?
    ''', (genre['id'], PER_PAGE, offset))

    all_genres = query_db("SELECT * FROM genres ORDER BY name")

    return render_template('genre.html',
                           genre=genre,
                           movies=movies,
                           all_genres=all_genres,
                           sort=sort,
                           page=page,
                           total_pages=total_pages)


@app.route('/search/title/')
def advanced_search():
    """Advanced search with filters."""
    genre = request.args.get('genre', '')
    year_from = request.args.get('year_from', '', type=str)
    year_to = request.args.get('year_to', '', type=str)
    rating_from = request.args.get('rating_from', '', type=str)
    rating_to = request.args.get('rating_to', '', type=str)
    sort = request.args.get('sort', 'rating')
    page = request.args.get('page', 1, type=int)

    # Build query
    conditions = ["1=1"]
    params = []

    if genre:
        conditions.append('''
            m.id IN (SELECT mg.movie_id FROM movie_genres mg
                     JOIN genres g ON g.id = mg.genre_id WHERE g.name = ?)
        ''')
        params.append(genre)

    if year_from:
        conditions.append("m.year >= ?")
        params.append(int(year_from))

    if year_to:
        conditions.append("m.year <= ?")
        params.append(int(year_to))

    if rating_from:
        conditions.append("m.rating >= ?")
        params.append(float(rating_from))

    if rating_to:
        conditions.append("m.rating <= ?")
        params.append(float(rating_to))

    where_clause = " AND ".join(conditions)

    sort_map = {
        'rating': 'rating DESC',
        'year': 'year DESC',
        'votes': 'num_votes DESC',
        'title': 'title ASC',
    }
    order = sort_map.get(sort, 'rating DESC')

    total = query_db(f"SELECT COUNT(*) as cnt FROM movies m WHERE {where_clause}", params, one=True)['cnt']
    total_pages = max(1, (total + PER_PAGE - 1) // PER_PAGE)
    offset = (page - 1) * PER_PAGE

    movies = query_db(f'''
        SELECT m.* FROM movies m
        WHERE {where_clause}
        ORDER BY {order}
        LIMIT ? OFFSET ?
    ''', params + [PER_PAGE, offset])

    all_genres = query_db("SELECT * FROM genres ORDER BY name")

    return render_template('advanced_search.html',
                           movies=movies,
                           all_genres=all_genres,
                           genre=genre,
                           year_from=year_from,
                           year_to=year_to,
                           rating_from=rating_from,
                           rating_to=rating_to,
                           sort=sort,
                           page=page,
                           total_pages=total_pages)


# ---------------------------------------------------------------------------
# Auth Routes
# ---------------------------------------------------------------------------


@app.route('/auth/login', methods=['GET', 'POST'])
def login():
    """Login page."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        user = query_db("SELECT * FROM users WHERE username = ?", (username,), one=True)
        if user and check_password_hash(user['password_hash'], password):
            session['user'] = {
                'id': user['id'],
                'username': user['username'],
                'email': user['email']
            }
            flash('Welcome back!', 'success')
            next_url = request.args.get('next', url_for('index'))
            return redirect(next_url)
        else:
            flash('Invalid username or password.', 'error')

    return render_template('login.html')


@app.route('/auth/register', methods=['GET', 'POST'])
def register():
    """Register page."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        errors = []
        if not username or len(username) < 3:
            errors.append('Username must be at least 3 characters.')
        if not email or '@' not in email:
            errors.append('Please enter a valid email address.')
        if not password or len(password) < 6:
            errors.append('Password must be at least 6 characters.')
        if password != confirm_password:
            errors.append('Passwords do not match.')

        # Check if username/email already exists
        existing = query_db("SELECT id FROM users WHERE username = ? OR email = ?",
                            (username, email), one=True)
        if existing:
            errors.append('Username or email already exists.')

        if errors:
            for err in errors:
                flash(err, 'error')
        else:
            user_id = execute_db('''
                INSERT INTO users (username, email, password_hash, watchlist_json, created_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (username, email, generate_password_hash(password), '[]', datetime.now().isoformat()))

            session['user'] = {
                'id': user_id,
                'username': username,
                'email': email
            }
            flash('Account created successfully!', 'success')
            return redirect(url_for('index'))

    return render_template('register.html')


@app.route('/auth/logout')
def logout():
    """Logout."""
    session.pop('user', None)
    flash('You have been signed out.', 'success')
    return redirect(url_for('index'))


# ---------------------------------------------------------------------------
# User Routes (login required)
# ---------------------------------------------------------------------------


@app.route('/watchlist/')
@login_required
def watchlist():
    """User's watchlist page."""
    watchlist_ids = get_user_watchlist_ids()
    movies = []
    for imdb_id in watchlist_ids:
        movie = query_db("SELECT * FROM movies WHERE imdb_id = ?", (imdb_id,), one=True)
        if movie:
            movies.append(movie)

    return render_template('watchlist.html', movies=movies)


# ---------------------------------------------------------------------------
# API Routes (AJAX)
# ---------------------------------------------------------------------------


@app.route('/api/watchlist/add', methods=['POST'])
def api_watchlist_add():
    """Add movie to watchlist (AJAX)."""
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Login required'}), 401

    data = request.get_json() if request.is_json else request.form
    imdb_id = data.get('imdb_id', '')

    if not imdb_id:
        return jsonify({'success': False, 'error': 'Missing imdb_id'}), 400

    user = query_db("SELECT * FROM users WHERE id = ?", (session['user']['id'],), one=True)
    if not user:
        return jsonify({'success': False, 'error': 'User not found'}), 404

    watchlist = json.loads(user['watchlist_json'] or '[]')
    if imdb_id not in watchlist:
        watchlist.append(imdb_id)
        execute_db("UPDATE users SET watchlist_json = ? WHERE id = ?",
                   (json.dumps(watchlist), session['user']['id']))

    return jsonify({'success': True, 'watchlist': watchlist})


@app.route('/api/watchlist/remove', methods=['POST'])
def api_watchlist_remove():
    """Remove movie from watchlist (AJAX)."""
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Login required'}), 401

    data = request.get_json() if request.is_json else request.form
    imdb_id = data.get('imdb_id', '')

    if not imdb_id:
        return jsonify({'success': False, 'error': 'Missing imdb_id'}), 400

    user = query_db("SELECT * FROM users WHERE id = ?", (session['user']['id'],), one=True)
    if not user:
        return jsonify({'success': False, 'error': 'User not found'}), 404

    watchlist = json.loads(user['watchlist_json'] or '[]')
    if imdb_id in watchlist:
        watchlist.remove(imdb_id)
        execute_db("UPDATE users SET watchlist_json = ? WHERE id = ?",
                   (json.dumps(watchlist), session['user']['id']))

    return jsonify({'success': True, 'watchlist': watchlist})


@app.route('/api/review/submit', methods=['POST'])
def api_review_submit():
    """Submit a review (AJAX)."""
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Login required'}), 401

    data = request.get_json() if request.is_json else request.form
    imdb_id = data.get('imdb_id', '')
    rating = int(data.get('rating', 0))
    title = str(data.get('title', '')).strip()
    content = str(data.get('content', '')).strip()
    spoiler = data.get('spoiler', False)

    if not imdb_id:
        return jsonify({'success': False, 'error': 'Missing imdb_id'}), 400
    if not content:
        return jsonify({'success': False, 'error': 'Review content is required'}), 400
    if rating < 1 or rating > 10:
        return jsonify({'success': False, 'error': 'Rating must be between 1 and 10'}), 400

    movie = query_db("SELECT id FROM movies WHERE imdb_id = ?", (imdb_id,), one=True)
    if not movie:
        return jsonify({'success': False, 'error': 'Movie not found'}), 404

    review_id = execute_db('''
        INSERT INTO reviews (movie_id, user_name, rating, title, content, date, helpful_count, total_votes, spoiler)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (movie['id'], session['user']['username'], rating, title, content,
          datetime.now().strftime('%Y-%m-%d'), 0, 0, 1 if spoiler else 0))

    return jsonify({'success': True, 'review_id': review_id})


@app.route('/api/rate', methods=['POST'])
def api_rate():
    """Rate a movie (AJAX)."""
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Login required'}), 401

    data = request.get_json() if request.is_json else request.form
    imdb_id = data.get('imdb_id', '')
    rating = int(data.get('rating', 0))

    if not imdb_id:
        return jsonify({'success': False, 'error': 'Missing imdb_id'}), 400
    if rating < 1 or rating > 10:
        return jsonify({'success': False, 'error': 'Rating must be between 1 and 10'}), 400

    movie = query_db("SELECT * FROM movies WHERE imdb_id = ?", (imdb_id,), one=True)
    if not movie:
        return jsonify({'success': False, 'error': 'Movie not found'}), 404

    # Simple rating update - average in the new rating
    current_rating = movie['rating'] or 0
    current_votes = movie['num_votes'] or 0
    new_votes = current_votes + 1
    new_rating = round(((current_rating * current_votes) + rating) / new_votes, 1)

    execute_db("UPDATE movies SET rating = ?, num_votes = ? WHERE imdb_id = ?",
               (new_rating, new_votes, imdb_id))

    return jsonify({'success': True, 'new_rating': new_rating, 'new_votes': new_votes})


# ---------------------------------------------------------------------------
# Env Support Routes (hidden)
# ---------------------------------------------------------------------------


@app.route('/env/reset')
def env_reset():
    """Reset database to seed state."""
    db = get_db()
    # Drop all data and re-seed
    tables = ['reviews', 'movie_cast', 'movie_crew', 'movie_genres', 'featured_lists', 'movies', 'persons', 'genres', 'users']
    for table in tables:
        db.execute(f"DELETE FROM {table}")
    db.commit()
    seed_db()
    return jsonify({'success': True, 'message': 'Database reset to seed state'})


@app.route('/env/status')
def env_status():
    """Return JSON status of the site."""
    movie_count = query_db("SELECT COUNT(*) as cnt FROM movies", one=True)['cnt']
    person_count = query_db("SELECT COUNT(*) as cnt FROM persons", one=True)['cnt']
    review_count = query_db("SELECT COUNT(*) as cnt FROM reviews", one=True)['cnt']
    user_count = query_db("SELECT COUNT(*) as cnt FROM users", one=True)['cnt']
    genre_count = query_db("SELECT COUNT(*) as cnt FROM genres", one=True)['cnt']

    return jsonify({
        'status': 'running',
        'database': DATABASE,
        'counts': {
            'movies': movie_count,
            'persons': person_count,
            'reviews': review_count,
            'users': user_count,
            'genres': genre_count,
        },
        'version': '1.0.0',
        'timestamp': datetime.now().isoformat()
    })


@app.route('/env/user/<username>/watchlist')
def env_user_watchlist(username):
    """Get user watchlist as JSON."""
    user = query_db("SELECT * FROM users WHERE username = ?", (username,), one=True)
    if not user:
        return jsonify({'success': False, 'error': 'User not found'}), 404

    watchlist_ids = json.loads(user['watchlist_json'] or '[]')
    movies = []
    for imdb_id in watchlist_ids:
        movie = query_db("SELECT imdb_id, title, year, rating FROM movies WHERE imdb_id = ?",
                         (imdb_id,), one=True)
        if movie:
            movies.append(dict(movie))

    return jsonify({
        'success': True,
        'username': username,
        'watchlist': watchlist_ids,
        'movies': movies
    })


# ---------------------------------------------------------------------------
# Error Handlers
# ---------------------------------------------------------------------------


@app.errorhandler(404)
def page_not_found(e):
    """Custom 404 page."""
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(e):
    """Custom 500 page."""
    return render_template('500.html'), 500


# ---------------------------------------------------------------------------
# Template Context Processors
# ---------------------------------------------------------------------------


@app.context_processor
def inject_globals():
    """Inject global template variables."""
    return {
        'current_year': datetime.now().year,
        'app_version': '1.0.0',
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
