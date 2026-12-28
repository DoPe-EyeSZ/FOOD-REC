#Flask tools
from flask import Blueprint, current_app, redirect, url_for, render_template, request, session, flash, jsonify

#Security
from werkzeug.security import generate_password_hash, check_password_hash

#Data functions
from data import data_functions, interact_data, cuisine_data, user_data, restaurant_data, user_model_data

#ML functions
from ML import reccomendation, ml_model

from api.api_function import PlacesAPIError
from flask_wtf.csrf import CSRFError
import psycopg2

from app import limiter

#Loading api keys
from dotenv import load_dotenv
load_dotenv()


submission = Blueprint("submission", __name__, template_folder="templates")

COLD_START_RATINGS = 30
MAX_DISTANCE_MILES = 30


#Logs the full error for us; the user only sees a safe message. Call from an except block
def show_error(message=None, status=500, back="submission.user_submission"):
    current_app.logger.exception("Request failed: %s", request.path)
    return render_template("error_page.html", message=message, back=back), status


#Catches database errors raised outside a route's own try block, such as a failed connection
@submission.errorhandler(psycopg2.Error)
def database_error(e):
    return show_error()


#A form was posted without a valid token: the page was open too long, or another site sent it
@submission.errorhandler(CSRFError)
def csrf_error(e):
    current_app.logger.warning("Form token rejected: %s", request.path)
    message = "This page expired, so nothing was saved. Please try again."

    if "user_id" not in session:
        flash(message, "error")
        return redirect(url_for("submission.login"))

    return render_template("error_page.html", message=message, back="submission.user_submission"), 400


#Returns (lat, lng, miles), or None if any value is missing, not a number or out of range
def read_search_form(form):
    try:
        lat = float(form.get("lat", ""))
        lng = float(form.get("lng", ""))
        miles = int(form.get("max_distance", ""))
    except ValueError:
        return None

    if -90 <= lat <= 90 and -180 <= lng <= 180 and 1 <= miles <= MAX_DISTANCE_MILES:
        return lat, lng, miles

    return None


#Returns a message for the user if the signup details are not allowed, otherwise None
def signup_problem(username, password, password_check):
    if not 1 <= len(username) <= 30 or not username.isprintable():
        return "Username must be 1 to 30 characters"
    if not 8 <= len(password) <= 128:
        return "Password must be 8 to 128 characters"
    if password != password_check:
        return "Your password does not match"
    return None


@submission.route("/", methods = ["POST", "GET"])
@submission.route("/login", methods = ["POST", "GET"])
@limiter.limit("10 per minute")
def login():
    if request.method == "POST":
        connection = data_functions.get_connection("prod")
        try:
            #Creating table
            user_data.create_user_table(connection)
            restaurant_data.create_restaurant_table(connection)
            connection.commit()

            user_name = request.form.get("username", "")
            password = request.form.get("password", "")

            user_credentials = user_data.fetch_user_credentials(connection, user_name)
            

            if user_credentials and check_password_hash(user_credentials[1], password):
                session.clear()     #Drop anything left from a previous user
                session["user_id"] = user_credentials[0]
                flash("Login Successful", "success")
                return redirect(url_for("submission.user_submission"))
                
            else:
                flash("Wrong username or password", "error")
                return redirect(url_for("submission.login"))
            
        except Exception:
            return show_error()
        
        finally:
            if 'connection' in locals():
                    connection.close()

    else:

        return render_template("login.html")


@submission.route("/logout", methods = ["GET"])
@limiter.limit("5 per minute")
def logout():
    if "user_id" in session:
        session.clear()
        flash("Logout Successful", "success")
    
    else:
        flash("You're not logged in", "error")

    return redirect(url_for("submission.login"))



@submission.route("/signup", methods = ["POST", "GET"])
@limiter.limit("10 per minute")
def signup():

    if "user_id" in session:
        flash("You're already logged in", "info")
        return redirect(url_for("submission.user_submission"))

    connection = data_functions.get_connection("prod")
    try:
        #After user submits signup form
        if request.method == "POST":

            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            password_check = request.form.get("password_check", "")

            problem = signup_problem(username, password, password_check)
            if problem:
                flash(problem, "error")
                return render_template("signup.html"), 400

            user_data.create_user_table(connection)
            restaurant_data.create_restaurant_table(connection)
            connection.commit()

            #Create new account if user does not exist
            if not user_data.fetch_user_credentials(connection, username):

                pw_hash = generate_password_hash(password)
                user_data.create_user(connection, username, pw_hash)
                connection.commit()
                user_id = user_data.fetch_user_credentials(connection, username)[0]
                session.clear()
                session["user_id"] = user_id
                flash("Account successfully created", "success")
                return redirect(url_for("submission.user_submission"))

            #User name already exists
            else:
                flash("Username already exists", "error")
            

        return render_template("signup.html")
    
    except Exception:
        return show_error()

    finally:
        if connection:
            connection.close()




@submission.route("/user_submission", methods = ["POST", "GET"])
@limiter.limit("20 per hour")
def user_submission():
    if "user_id" not in session:
        return redirect(url_for("submission.login"))

    connection = data_functions.get_connection("prod")
    try:
        
        user_model_data.create_user_models_table(connection)
        interact_data.create_interact_table(connection)
        cuisine_data.create_cuisine_table(connection)
        connection.commit()

        #For after user logs in
        if request.method == "GET":     
            curr_interactions = interact_data.fetch_user_interactions(connection, session["user_id"])
            model_row = user_model_data.fetch_model_data(connection, session["user_id"])
            
            #Cold start: too few ratings, or never finished the first round
            if len(curr_interactions) < 10 or (model_row is None and len(curr_interactions) < COLD_START_RATINGS):
                suggestions = reccomendation.get_recs(34.0961, -118.1058, 5, None, None, connection, session["user_id"], True)
                suggestions += reccomendation.get_recs(40.6815, -73.8365, 5, None, None, connection, session["user_id"], True)
                suggestions += reccomendation.get_recs(37.3394, -121.8950, 5, None, None, connection, session["user_id"], True)

                if not suggestions:
                    raise PlacesAPIError("Google returned no restaurants for any cold start location")

                flash(f"Help us personalize your suggestions by rating {len(suggestions)} restaurants.", "info")

                session["suggestions"] = suggestions
                session["index"] = 0
                session["training"] = True

                return redirect(url_for("submission.show_restaurant"))


            #Train if there is no model yet, or after 50 or more new interactions
            if model_row is None or (len(curr_interactions) - model_row[4]) >= 50:
                trained = ml_model.train_save_model(connection, session.get("user_id"), coldstart=False, prod_mode=True)

                if trained is None:
                    flash("Your answers have been almost all the same, so we can't tell what you like yet. "
                          "Suggestions will be random until you have at least two Try and two Pass ratings.", "info")


            return render_template("submission.html")

        else:
        
            #User's Input
            search = read_search_form(request.form)
            if search is None:
                flash(f"Please allow location access and enter a whole number of miles from 1 to {MAX_DISTANCE_MILES}.", "error")
                return render_template("submission.html"), 400

            lat, lng, max_distance = search

            #Load model
            model, scaler = user_model_data.load_user_model(connection, session["user_id"])

            top10 = reccomendation.get_recs(lat, lng, max_distance, model, scaler, connection, user_id = session["user_id"], training= False)

            if not top10:
                flash("No restaurants found in that area. Try a larger distance.", "info")
                return render_template("submission.html")

            session["suggestions"] = top10
            session["index"] = 0
            session.pop("training", None)
                
            return redirect(url_for("submission.show_restaurant"))
        

    except PlacesAPIError:
        return show_error("We couldn't get restaurants from Google right now. Please try again in a minute.", 502)

    except Exception:
        return show_error()

    finally:
        if 'connection' in locals():
            connection.close()
            
    
    

@submission.route("/show_restaurant")
@limiter.limit("30 per minute")
def show_restaurant():
    if "user_id" not in session:
        return redirect(url_for("submission.login"))
    
    suggestions = session.get("suggestions", [])
    index = session.get("index", 0)

    #Nothing left to rate
    if index >= len(suggestions):
        return redirect(url_for("submission.user_submission"))

    num_to_price = {5: "$", 4: "$$", 3: "$$$", 2: "$$$$", 1: "$$$$$"}
    
    try:
        if "training" in session:
            restaurant_to_display = dict(suggestions[index])     #Copy, so the saved values stay unformatted
            restaurant_to_display["cuisine"] = restaurant_to_display["cuisine"].replace("_", " ").title()   #Add proper format
            restaurant_to_display["price_level"] = num_to_price.get(restaurant_to_display["price_level"], "N/A")    #Add $ signs

        else:
            restaurant_to_display = dict(suggestions[index][0])
            restaurant_to_display["cuisine"] = restaurant_to_display["cuisine"].replace("_", " ").title()
            restaurant_to_display["price_level"] = num_to_price.get(restaurant_to_display["price_level"], "N/A")
        
        return render_template("display_restaurant.html", displayed_restaurant = restaurant_to_display, training = session.get("training", False))
    
    except Exception:
        return show_error()
        


@submission.route("/process_response", methods = ["POST"])
@limiter.limit("30 per minute")
def process_response():
    if "user_id" not in session:
            return redirect(url_for("submission.login"))

    num_to_price = {5: "$",4: "$$", 3: "$$$", 2: "$$$$", 1: "$$$$$"}

    suggestions = session.get("suggestions", [])
    index = session.get("index", 0)

    #Nothing left to rate, such as when the summary page is refreshed
    if index >= len(suggestions):
        return redirect(url_for("submission.user_submission"))

    #The browser only sends which restaurant was answered and the answer. Everything else comes
    #from the signed session, so editing the page cannot change a restaurant's details
    restaurant = suggestions[index] if "training" in session else suggestions[index][0]
    response = request.form.get("response")

    if response not in ("0", "1"):
        return render_template("error_page.html", message="That answer wasn't valid. Please choose Try or Pass.", back="submission.show_restaurant"), 400

    #An old page was submitted, so show the current restaurant instead of saving the wrong one
    if request.form.get("place_id") != restaurant["id"]:
        return redirect(url_for("submission.show_restaurant"))

    response = int(response)
    connection = data_functions.get_connection("prod")

    try:
        #Saving Restaurant data
        restaurant_data.insert_restaurant(connection, restaurant["id"], restaurant["dineIn"], restaurant["takeout"], restaurant["vegan"],
                                          restaurant["price_level"], restaurant["cuisine"], restaurant["name"])
        
        #Saving interaction
        interact_data.insert_user_interaction(connection, restaurant["id"], restaurant["rating"], restaurant["rating_count"],
                                              restaurant["is_open"], restaurant["drive_time"], response, user_id=session["user_id"])

        #Saving cuisine
        cuisine_data.upsert_cuisine_stats(connection, restaurant["cuisine"], response, session["user_id"])

        #Save all three together, then move on. If any failed, nothing is saved and the user can retry
        connection.commit()
        session["index"] = index + 1


        #Continue to show suggested restaurants
        if session["index"] < len(suggestions):
            return redirect(url_for("submission.show_restaurant"))
        
        #All restaurants has been shown
        else:
            if "training" in session:
                session.pop("training", None)
                trained = ml_model.train_save_model(connection, session["user_id"], coldstart=True, prod_mode=True)

                #If it could not train, the next page explains why
                if trained:
                    flash("Training complete. Recommendations will improve as you continue using the app.", "success")

                return redirect(url_for("submission.user_submission"))
            
            #ORDER: name, dinein, takeout, vegan, price, cuisine, rating, rating count, opening, drive, acceptance
            recent_restaurants = data_functions.join_recent_restaurants(connection, session["user_id"], len(suggestions))[::-1]

            #Stores all data for front end
            full_summary = []
            
            #Combines important feature data with acceptance probability
            for x in range(len(suggestions)):
                restaurant = list(recent_restaurants[x])      #Retrieve individual restaurant 

                #Convert probability to percentage (None if there was no model yet)
                probability = suggestions[x][1]
                restaurant.append(None if probability is None else round(probability * 100, 2))

                restaurant[4] = num_to_price.get(restaurant[4], "N/A")     #Replace pricing number w '$'

                restaurant[5] = restaurant[5].replace("_", " ").title()     #Formalize cuisine display

                full_summary.append(restaurant)
                
            keys = ["name", "dine_in", "take_out", "vegan", "price", "cuisine", 
                "rating", "rating_count", "open", "drive", "accept", "accept_prob"]

            #Convert to dictionary
            suggested_restaurant = [dict(zip(keys, place)) for place in full_summary]
                

            return render_template("summary.html", displayed_restaurants = suggested_restaurant)
        
    except Exception:
        #Go back to the same restaurant so the rating can be retried
        more_to_rate = session["index"] < len(suggestions)
        return show_error(back="submission.show_restaurant" if more_to_rate else "submission.user_submission")

    finally:
        if 'connection' in locals():
            connection.close()
        


@submission.route("/statistics", methods = ["GET"])
@limiter.limit("30 per minute")
def statistics():
    if "user_id" not in session:
        return redirect(url_for("submission.login"))
    
    connection = data_functions.get_connection("prod")
    try:
        frontend_data = {}

        all_cuisines = cuisine_data.fetch_all_cuisine(connection, session["user_id"])
        all_interactions = interact_data.fetch_user_interactions(connection, session["user_id"])

        highest_appearance = []
        highest_acceptance = []

        for info in all_cuisines:
            cuisine = info[1].replace("_", " ").title()
            appear = info[2]
            accept = info[3]

            ratio = round((accept/appear)*100, 2)            
            if appear > 3:
                highest_acceptance.append([cuisine, ratio])
            highest_appearance.append([cuisine, appear])

        highest_appearance.sort(key = lambda c: c[1], reverse=True)
        highest_acceptance.sort(key = lambda c:c[1], reverse=True)

        frontend_data["highest_appearance"] = highest_appearance[:10]       #Cuisine user seen the most
        frontend_data["highest_acceptance"] = highest_acceptance[:10]       #Cuisine user likes the most (with ratio)
        frontend_data["all_cuisine_len"] = len(all_cuisines)        #Number of cuisines users have seen
        frontend_data["all_interaction_len"] = len(all_interactions)        #Number of restaurants interacted with

        
        return render_template("stats.html", frontend_data = frontend_data)
    
    except Exception:
        return show_error()

    finally:
        if connection:
            connection.close()

        
    

@submission.route("/delete_user", methods=["GET", "POST"])
@limiter.limit("3 per hour")
def delete_user():
    if "user_id" not in session:
        return redirect(url_for("submission.login"))

    if request.method == "GET":
        return render_template("delete_account.html")

    connection = data_functions.get_connection("prod")
    try:
        user_id = session["user_id"]
        user_info = user_data.fetch_user_id_credentials(connection, user_id)
        input_pw = request.form.get("password", "")

        if user_info and check_password_hash(user_info[1], input_pw):
            interact_data.delete_user_interactions(connection, user_id)
            cuisine_data.delete_cuisines(connection, user_id)
            user_model_data.delete_user_model(connection, user_id)
            user_data.delete_user(connection, user_id)
            connection.commit()     #All four deletes succeed together or not at all
            session.clear()
            flash("Account successfully deleted", "success")
        else:
            flash("Incorrect password", "error")
            return redirect(url_for("submission.delete_user"))

    except Exception:
        return show_error()

    finally:
        if connection:
            connection.close()

    return redirect(url_for("submission.login"))


@submission.errorhandler(429)
def ratelimit_handler(e):
    if "user_id" in session:
        return render_template("ratelim_login.html"), 429

    return render_template("ratelim_logout.html"), 429
