import psycopg2
import time
import datetime
import random
import string
from psycopg2 import Error
from functools import wraps


# --- ДЕКОРАТОР ДЛЯ ЗАВДАННЯ 3 ---
def timeit(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        elapsed_time = (end_time - start_time) * 1000
        if result is not None:
            print(f"\n[INFO] Function '{func.__name__}' executed in {elapsed_time:.4f} milliseconds\n")
        return result

    return wrapper


class Model:

    def __init__(self):
        try:
            self.conn = psycopg2.connect(
                dbname="postgres",
                user="postgres",
                password="1234",
                host="localhost",
                port="4321"
            )
            print("Database connection successful.")
        except Error as e:
            print(f"FATAL: Database connection error: {e}")
            self.conn = None

    def close_connection(self):
        if self.conn:
            self.conn.close()

    # -----------------------------------------------------------------
    # ПРОСТИЙ ПЕРЕГЛЯД (ЗАВДАННЯ 1 - 'Show data')
    # -----------------------------------------------------------------

    def get_all_users(self):
        c = self.conn.cursor()
        result = None
        try:
            c.execute('SELECT * FROM public."user" ORDER BY user_id')
            result = c.fetchall()
        except Error as e:
            print(f"An error occurred: {e}")
            self.conn.rollback()
        finally:
            c.close()
        return result

    def get_all_workouts(self):
        c = self.conn.cursor()
        result = None
        try:
            c.execute('SELECT * FROM public.workout ORDER BY workout_id')
            result = c.fetchall()
        except Error as e:
            print(f"An error occurred: {e}")
            self.conn.rollback()
        finally:
            c.close()
        return result

    def get_all_user_workouts(self):
        c = self.conn.cursor()
        result = None
        try:
            c.execute('SELECT * FROM public.user_workout ORDER BY user_workout_id')
            result = c.fetchall()
        except Error as e:
            print(f"An error occurred: {e}")
            self.conn.rollback()
        finally:
            c.close()
        return result

    def get_all_health_metrics(self):
        c = self.conn.cursor()
        result = None
        try:
            c.execute('SELECT * FROM public."health metrics" ORDER BY metrics_id')
            result = c.fetchall()
        except Error as e:
            print(f"An error occurred: {e}")
            self.conn.rollback()
        finally:
            c.close()
        return result

    def get_all_friendships(self):
        c = self.conn.cursor()
        result = None
        try:
            c.execute('SELECT * FROM public.friendship ORDER BY date')
            result = c.fetchall()
        except Error as e:
            print(f"An error occurred: {e}")
            self.conn.rollback()
        finally:
            c.close()
        return result

    # -----------------------------------------------------------------
    # ПОШУК (ЗАВДАННЯ 3 - Базовий)
    # -----------------------------------------------------------------

    @timeit
    def get_data_in_range(self, request):
        c = self.conn.cursor()
        result = None
        try:
            commands = request.split(' ')
            table_name = commands[0]
            field_name = commands[1]
            start_value = commands[2]
            end_value = commands[3]
            order_field = commands[4]

            if table_name == "health":
                table_name = '"health metrics"'

            query = f'SELECT * FROM public.{table_name} WHERE {field_name} BETWEEN {start_value} AND {end_value} ORDER BY {order_field}'
            c.execute(query)

            rows_affected = c.rowcount
            result = c.fetchall()
            print(f"\n{rows_affected} rows affected.\n")
        except Error as e:
            print(f"An error occurred: {e}")
            self.conn.rollback()
        finally:
            c.close()
        return result

    @timeit
    def get_data_by_field_like(self, request):
        c = self.conn.cursor()
        result = None
        try:
            commands = request.split(' ')
            table_name = commands[0]
            req_field = commands[1]
            search_req = commands[2]
            order_field = commands[3]

            if table_name == "health":
                table_name = '"health metrics"'

            query = f'SELECT * FROM public.{table_name} WHERE {req_field} LIKE \'%{search_req}%\' ORDER BY {order_field}'
            c.execute(query)

            rows_affected = c.rowcount
            result = c.fetchall()
            print(f"\n{rows_affected} rows affected.\n")
        except Error as e:
            print(f"An error occurred: {e}")
            self.conn.rollback()
        finally:
            c.close()
        return result

    # -----------------------------------------------------------------
    # ПОШУК (ЗАВДАННЯ 3 - Складні запити JOIN/GROUP BY)
    # -----------------------------------------------------------------

    @timeit
    def search_workouts_by_username(self, name_pattern):
        c = self.conn.cursor()
        result = None
        try:
            query = """
                SELECT u.first_name, u.last_name, w.type_workout, uw.date, uw."time"
                FROM public.user_workout uw
                JOIN public."user" u ON uw.user_user_id = u.user_id
                JOIN public.workout w ON uw.workout_workout_id = w.workout_id
                WHERE u.first_name LIKE %s
                ORDER BY u.last_name, uw.date
            """
            c.execute(query, (f"%{name_pattern}%",))
            result = c.fetchall()
            print(f"\n{c.rowcount} rows found.\n")
        except Error as e:
            print(f"An error occurred: {e}")
            self.conn.rollback()
        finally:
            c.close()
        return result

    @timeit
    def search_users_by_pulse(self, min_pulse):
        c = self.conn.cursor()
        result = None
        try:
            query = """
                SELECT DISTINCT u.user_id, u.first_name, u.last_name, hm.pulse
                FROM public."user" u
                JOIN public.user_workout uw ON u.user_id = uw.user_user_id
                JOIN public."health metrics" hm ON uw.user_workout_id = hm.user_workout_id
                WHERE hm.pulse > %s
                ORDER BY hm.pulse DESC
            """
            c.execute(query, (min_pulse,))
            result = c.fetchall()
            print(f"\n{c.rowcount} users found.\n")
        except Error as e:
            print(f"An error occurred: {e}")
            self.conn.rollback()
        finally:
            c.close()
        return result

    @timeit
    def get_workout_counts_by_user(self):
        c = self.conn.cursor()
        result = None
        try:
            query = """
                SELECT u.user_id, u.first_name, u.last_name, COUNT(uw.user_workout_id) AS workout_count
                FROM public."user" u
                LEFT JOIN public.user_workout uw ON u.user_id = uw.user_user_id
                GROUP BY u.user_id, u.first_name, u.last_name
                ORDER BY workout_count DESC
            """
            c.execute(query)
            result = c.fetchall()
            print(f"\n{c.rowcount} users/groups found.\n")
        except Error as e:
            print(f"An error occurred: {e}")
            self.conn.rollback()
        finally:
            c.close()
        return result

    # -----------------------------------------------------------------
    # ДОДАВАННЯ (ЗАВДАННЯ 1)
    # -----------------------------------------------------------------

    def add_user(self, first_name, last_name, email, phone, date_registration):
        c = self.conn.cursor()
        try:
            c.execute('SELECT MAX(user_id) FROM public."user"')
            latest_id = c.fetchone()[0] or 0
            c.execute(
                'INSERT INTO public."user" (user_id, first_name, last_name, email, phone, date_registration) VALUES (%s, %s, %s, %s, %s, %s)',
                (latest_id + 1, first_name, last_name, email, phone, date_registration)
            )
            self.conn.commit()
            print(f"\n1 user added successfully.")
        except Error as e:
            self.conn.rollback()
            print(f"An error occurred: {e}")
        finally:
            c.close()

    def add_workout(self, type_workout):
        c = self.conn.cursor()
        try:
            c.execute('SELECT MAX(workout_id) FROM public.workout')
            latest_id = c.fetchone()[0] or 0
            c.execute(
                'INSERT INTO public.workout (workout_id, type_workout) VALUES (%s, %s)',
                (latest_id + 1, type_workout)
            )
            self.conn.commit()
            print(f"\n1 workout added successfully.")
        except Error as e:
            self.conn.rollback()
            print(f"An error occurred: {e}")
        finally:
            c.close()

    def add_user_workout(self, user_id, workout_id, date, time):
        c = self.conn.cursor()
        try:
            c.execute('SELECT MAX(user_workout_id) FROM public.user_workout')
            latest_id = c.fetchone()[0] or 0
            c.execute(
                'INSERT INTO public.user_workout (user_workout_id, user_user_id, workout_workout_id, date, "time") VALUES (%s, %s, %s, %s, %s)',
                (latest_id + 1, user_id, workout_id, date, time)
            )
            self.conn.commit()
            print(f"\n1 user_workout added successfully.")
        except Error as e:
            self.conn.rollback()
            print(f"An error occurred: {e}")
        finally:
            c.close()

    def add_health_metric(self, user_workout_id, steps, pulse, calories, measurement_date):
        c = self.conn.cursor()
        try:
            c.execute('SELECT MAX(metrics_id) FROM public."health metrics"')
            latest_id = c.fetchone()[0] or 0
            c.execute(
                'INSERT INTO public."health metrics" (metrics_id, user_workout_id, steps, pulse, calories, measurement_date) VALUES (%s, %s, %s, %s, %s, %s)',
                (latest_id + 1, user_workout_id, steps, pulse, calories, measurement_date)
            )
            self.conn.commit()
            print(f"\n1 health_metric added successfully.")
        except Error as e:
            self.conn.rollback()
            print(f"An error occurred: {e}")
        finally:
            c.close()

    def add_friendship(self, user_id1, user_id2, status, date):
        c = self.conn.cursor()
        try:
            c.execute('SELECT MAX("user_id1,user_id2") FROM public.friendship')
            latest_id = c.fetchone()[0] or 0
            c.execute(
                'INSERT INTO public.friendship ("user_id1,user_id2", user_id1, user_id2, status, date) VALUES (%s, %s, %s, %s, %s)',
                (latest_id + 1, user_id1, user_id2, status, date)
            )
            self.conn.commit()
            print(f"\n1 friendship added successfully.")
        except Error as e:
            self.conn.rollback()
            print(f"An error occurred: {e}")
        finally:
            c.close()

    # -----------------------------------------------------------------
    # ОНОВЛЕННЯ (ЗАВДАННЯ 1)
    # -----------------------------------------------------------------

    def update_user(self, user_id, first_name, last_name, email, phone):
        c = self.conn.cursor()
        try:
            c.execute(
                'UPDATE public."user" SET first_name=%s, last_name=%s, email=%s, phone=%s WHERE user_id=%s',
                (first_name, last_name, email, phone, user_id)
            )
            self.conn.commit()
            rows_updated = c.rowcount
            print(f"\n{rows_updated} rows updated.\n")
        except Error as e:
            self.conn.rollback()
            print(f"An error occurred: {e}")
        finally:
            c.close()

    def update_workout(self, workout_id, type_workout):
        c = self.conn.cursor()
        try:
            c.execute(
                'UPDATE public.workout SET type_workout=%s WHERE workout_id=%s',
                (type_workout, workout_id)
            )
            self.conn.commit()
            rows_updated = c.rowcount
            print(f"\n{rows_updated} rows updated.\n")
        except Error as e:
            self.conn.rollback()
            print(f"An error occurred: {e}")
        finally:
            c.close()

    def update_user_workout(self, user_workout_id, user_id, workout_id, date, time):
        c = self.conn.cursor()
        try:
            c.execute(
                'UPDATE public.user_workout SET user_user_id=%s, workout_workout_id=%s, date=%s, "time"=%s WHERE user_workout_id=%s',
                (user_id, workout_id, date, time, user_workout_id)
            )
            self.conn.commit()
            rows_updated = c.rowcount
            print(f"\n{rows_updated} rows updated.\n")
        except Error as e:
            self.conn.rollback()
            print(f"An error occurred: {e}")
        finally:
            c.close()

    def update_health_metric(self, metrics_id, steps, pulse, calories, measurement_date):
        c = self.conn.cursor()
        try:
            c.execute(
                'UPDATE public."health metrics" SET steps=%s, pulse=%s, calories=%s, measurement_date=%s WHERE metrics_id=%s',
                (steps, pulse, calories, measurement_date, metrics_id)
            )
            self.conn.commit()
            rows_updated = c.rowcount
            print(f"\n{rows_updated} rows updated.\n")
        except Error as e:
            self.conn.rollback()
            print(f"An error occurred: {e}")
        finally:
            c.close()

    def update_friendship(self, user_id1_key, user_id2_key, new_status):
        c = self.conn.cursor()
        try:
            c.execute(
                'UPDATE public.friendship SET status=%s WHERE user_id1=%s AND user_id2=%s',
                (new_status, user_id1_key, user_id2_key)
            )
            self.conn.commit()
            rows_updated = c.rowcount
            print(f"\n{rows_updated} rows updated.\n")
        except Error as e:
            self.conn.rollback()
            print(f"An error occurred: {e}")
        finally:
            c.close()

    # -----------------------------------------------------------------
    # ВИДАЛЕННЯ (ЗАВДАННЯ 1)
    # -----------------------------------------------------------------

    def delete_data(self, table_name, field, value):
        c = self.conn.cursor()
        try:
            safe_table_name = f'public."{table_name}"'
            if table_name == "workout" or table_name == "friendship":
                safe_table_name = f'public.{table_name}'

            query = f'DELETE FROM {safe_table_name} WHERE {field} = %s'
            c.execute(query, (value,))
            self.conn.commit()
            print(f"\n{c.rowcount} rows deleted successfully! ")
        except Exception as e:
            print(f"An error occurred: {e}")
            self.conn.rollback()
        finally:
            c.close()

    # -----------------------------------------------------------------
    # ГЕНЕРАЦІЯ (ЗАВДАННЯ 2)
    # -----------------------------------------------------------------

    def fetch_query(self, query):
        c = self.conn.cursor()
        try:
            c.execute(query)
            result = c.fetchall()
            return result
        except Exception as e:
            print(f"Error fetching data: {str(e)}")
            return []
        finally:
            c.close()

    def execute_query(self, query):
        c = self.conn.cursor()
        try:
            c.execute(query)
            self.conn.commit()
        except Exception as e:
            print(f"Error executing query: {str(e)}")
            self.conn.rollback()
            raise e
        finally:
            c.close()

    @timeit
    def generate_users(self, num_users):
        try:
            query = 'SELECT MAX(user_id) FROM public."user"'
            max_user_id = self.fetch_query(query)
            max_user_id = max_user_id[0][0] if max_user_id[0][0] else 0

            query = f"""
                WITH generated_users AS (
                    SELECT 
                        (ROW_NUMBER() OVER () + {max_user_id}) AS user_id,
                        'FirstName_' || (ROW_NUMBER() OVER () + {max_user_id}) AS first_name,
                        'LastName_' || (ROW_NUMBER() OVER () + {max_user_id}) AS last_name,
                        'user' || (ROW_NUMBER() OVER () + {max_user_id}) || '@generated.com' AS email,
                        LPAD(CAST(FLOOR(RANDOM() * 1000000000) AS TEXT), 10, '0') AS phone,
                        NOW() - (INTERVAL '1 day' * FLOOR(RANDOM() * 365)) AS date_registration
                    FROM generate_series(1, {num_users})
                )
                INSERT INTO public."user" (user_id, first_name, last_name, email, phone, date_registration)
                SELECT user_id, first_name, last_name, email, phone, date_registration
                FROM generated_users
            """
            try:
                self.execute_query(query)
                print(f"\n{num_users} users generated successfully.\n")
            except Exception as e:
                print(f"Generation failed: The operation was rolled back.")
        except Exception as e:
            print(f"Error preparing user generation: {str(e)}")

    @timeit
    def generate_workouts(self, num_workouts):
        try:
            query = "SELECT MAX(workout_id) FROM public.workout"
            max_workout_id = self.fetch_query(query)
            max_workout_id = max_workout_id[0][0] if max_workout_id[0][0] else 0

            query = f"""
                WITH generated_workouts AS (
                    SELECT 
                        (ROW_NUMBER() OVER () + {max_workout_id}) AS workout_id,
                        -- ВИПРАВЛЕНО: Прибрано конкатенацію з ID
                        CASE (RANDOM() * 3)::int
                            WHEN 0 THEN 'Running'
                            WHEN 1 THEN 'Weightlifting'
                            WHEN 2 THEN 'Yoga'
                            ELSE 'Cycling'
                        END AS type_workout
                    FROM generate_series(1, {num_workouts})
                )
                INSERT INTO public.workout (workout_id, type_workout)
                SELECT workout_id, type_workout
                FROM generated_workouts
            """
            try:
                self.execute_query(query)
                print(f"\n{num_workouts} workouts generated successfully.\n")
            except Exception as e:
                print(f"Generation failed: The operation was rolled back.")
        except Exception as e:
            print(f"Error preparing workout generation: {str(e)}")

    @timeit
    def generate_user_workouts(self, num_user_workouts):
        try:
            user_count_data = self.fetch_query('SELECT COUNT(*) FROM public."user"')
            user_count = user_count_data[0][0] if user_count_data[0][0] else 0

            workout_count_data = self.fetch_query("SELECT COUNT(*) FROM public.workout")
            workout_count = workout_count_data[0][0] if workout_count_data[0][0] else 0

            if user_count == 0 or workout_count == 0:
                print("Error: Cannot generate user_workouts. 'user' and 'workout' tables must not be empty.")
                return

            query = "SELECT MAX(user_workout_id) FROM public.user_workout"
            max_user_workout_id = self.fetch_query(query)
            max_user_workout_id = max_user_workout_id[0][0] if max_user_workout_id[0][0] else 0

            query = f"""
                WITH series AS (
                    SELECT (ROW_NUMBER() OVER () + {max_user_workout_id}) AS new_id,
                           generate_series(1, {num_user_workouts}) AS s_id
                ),
                random_users AS (
                    SELECT user_id, ROW_NUMBER() OVER (ORDER BY RANDOM()) as rn
                    FROM public."user"
                ),
                random_workouts AS (
                    SELECT workout_id, ROW_NUMBER() OVER (ORDER BY RANDOM()) as rn
                    FROM public.workout
                )
                INSERT INTO public.user_workout (user_workout_id, user_user_id, workout_workout_id, date, "time")
                SELECT 
                    s.new_id,
                    ru.user_id AS user_user_id,
                    rw.workout_id AS workout_workout_id,
                    NOW()::date - (INTERVAL '1 day' * FLOOR(RANDOM() * 30)) AS date,
                    (NOW() - (INTERVAL '1 second' * FLOOR(RANDOM() * 86400)))::timetz AS "time"
                FROM series s
                JOIN random_users ru ON ru.rn = (s.s_id % {user_count}) + 1
                JOIN random_workouts rw ON rw.rn = (s.s_id % {workout_count}) + 1
            """
            try:
                self.execute_query(query)
                print(f"\n{num_user_workouts} user_workouts generated successfully.\n")
            except Exception as e:
                print(f"Generation failed: The operation was rolled back.")
        except Exception as e:
            print(f"Error preparing user_workout generation: {str(e)}")

    @timeit
    def generate_health_metrics(self, num_health_metrics):
        try:
            query = 'SELECT MAX(metrics_id) FROM public."health metrics"'
            max_metrics_id = self.fetch_query(query)
            max_metrics_id = max_metrics_id[0][0] if max_metrics_id[0][0] else 0

            query = f"""
                WITH generated_metrics AS (
                    SELECT 
                        (ROW_NUMBER() OVER () + {max_metrics_id}) AS metrics_id,
                        uw.user_workout_id,
                        (RANDOM() * 20000)::int AS steps,
                        (60 + RANDOM() * 120)::int AS pulse,
                        (100 + RANDOM() * 900)::int AS calories,
                        (uw.date + uw."time")::timestamptz AS measurement_date
                    FROM public.user_workout uw
                    LEFT JOIN public."health metrics" hm ON uw.user_workout_id = hm.user_workout_id
                    WHERE hm.metrics_id IS NULL -- Гарантує 1-to-1
                    ORDER BY RANDOM()
                    LIMIT {num_health_metrics}
                )
                INSERT INTO public."health metrics" (metrics_id, user_workout_id, steps, pulse, calories, measurement_date)
                SELECT metrics_id, user_workout_id, steps, pulse, calories, measurement_date
                FROM generated_metrics
            """
            try:
                self.execute_query(query)
                print(
                    f"\nHealth metrics generation attempted for {num_health_metrics} records.\n(Actual rows depend on available user_workouts without metrics).")
            except Exception as e:
                print(f"Generation failed: The operation was rolled back.")
        except Exception as e:
            print(f"Error generating health_metrics: {str(e)}")

    @timeit
    def generate_friendships(self, num_friendships):
        try:
            user_count_data = self.fetch_query('SELECT COUNT(*) FROM public."user"')
            user_count = user_count_data[0][0] if user_count_data[0][0] else 0

            if user_count < 2:
                print("Error: Cannot generate friendships. At least 2 users must exist.")
                return

            query = 'SELECT MAX("user_id1,user_id2") FROM public.friendship'
            max_friendship_id = self.fetch_query(query)
            max_friendship_id = max_friendship_id[0][0] if max_friendship_id[0][0] else 0

            query = f"""
                WITH series AS (
                    SELECT (ROW_NUMBER() OVER () + {max_friendship_id}) AS new_id,
                           generate_series(1, {num_friendships}) AS s_id
                ),
                random_users_1 AS (
                    SELECT user_id, ROW_NUMBER() OVER (ORDER BY RANDOM()) as rn
                    FROM public."user"
                ),
                random_users_2 AS (
                    SELECT user_id, ROW_NUMBER() OVER (ORDER BY RANDOM()) as rn
                    FROM public."user"
                )
                INSERT INTO public.friendship ("user_id1,user_id2", user_id1, user_id2, status, date)
                SELECT 
                    s.new_id, 
                    ru1.user_id AS user1, 
                    ru2.user_id AS user2,
                    CASE (RANDOM() * 2)::int
                        WHEN 0 THEN 'pending'
                        WHEN 1 THEN 'accepted'
                        ELSE 'blocked'
                    END AS status,
                    NOW()::date - (INTERVAL '1 day' * FLOOR(RANDOM() * 100)) AS date
                FROM series s
                JOIN random_users_1 ru1 ON ru1.rn = (s.s_id % {user_count}) + 1
                JOIN random_users_2 ru2 ON ru2.rn = ((s.s_id + 1) % {user_count}) + 1
                WHERE ru1.user_id <> ru2.user_id
                ON CONFLICT DO NOTHING
            """
            try:
                self.execute_query(query)
                print(f"\nFriendship generation attempted for {num_friendships} records.\n")
            except Exception as e:
                print(f"Generation failed: The operation was rolled back.")
        except Exception as e:
            print(f"Error generating friendships: {str(e)}")