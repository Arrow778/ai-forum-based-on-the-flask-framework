from sql_flask.MySQL_DB import ConMySQL
from Tools import get_time

newConMysql = ConMySQL()


# 用户注册
def insertUser(username, email, password, nickName, register_date):
    sql = """
            insert into users (username,nick_name,email,pwd,introduce,register_date) values (%s,%s,%s,%s,%s,%s)
                """
    with newConMysql.getConnect() as db:
        cur = db.cursor()
        cur.execute(
            sql,
            (
                username,
                nickName,
                email,
                password,
                "什么都没有！",
                register_date,
            ),
        )
        db.commit()
        res = cur.rowcount
        return res if res else 0


def check_user(username, pwd):
    print(f"check_user() username=>{username},email =>{pwd}")
    sql = """
            SELECT a.username, a.id, a.power FROM users AS a WHERE a.username = %s AND a.pwd = %s;
        """

    try:
        with newConMysql.getConnect() as db:
            cur = db.cursor()
            cur.execute(
                sql,
                (username, pwd),
            )
            result = cur.fetchone()
            return result if result else None
    except Exception as e:
        print(f"check_user() 错误！=> {e}")
        return None
    finally:
        print("check_user() finally")


def check_(username):
    sql = """
            SELECT username,power FROM users AS a WHERE a.username = %s;
        """
    with newConMysql.getConnect() as db:
        cursor = db.cursor()
        cursor.execute(sql, (username,))
        result = cursor.fetchone()
        return result if result else {}


# 登录时，检测账号密码是否正确
def d_login_check(username, password):
    sql = """
            SELECT COUNT(*) AS c FROM users AS a WHERE a.username = %s AND a.pwd = %s;
        """
    with newConMysql.getConnect() as db:
        cursor = db.cursor()
        cursor.execute(sql, (username, password))
        result = cursor.fetchone()
        return result["c"] if result else 0


# 重置密码
def resetPwd(new_pwd, username):
    # 判断密码是否为旧密码
    resx = checkPwdIsExists(username=username, newpwd=new_pwd)
    if resx:
        # 密码已存在
        return False

    else:
        sql = """
                UPDATE users SET pwd = %s WHERE username = %s;
            """
        with newConMysql.getConnect() as db:
            cursor = db.cursor()
            cursor.execute(sql, (new_pwd, username))
            db.commit()
            res = cursor.rowcount
            return res


def checkPwdIsExists(newpwd, username):
    sql = """
            SELECT count(*) AS `number` FROM users AS a WHERE a.username = %s AND a.pwd = %s;
        """
    with newConMysql.getConnect() as db:
        cursor = db.cursor()
        cursor.execute(sql, (username, newpwd))
        result = cursor.fetchone()
        return result["number"] if result else 0


# 获取当前用户登录的所有信息
def select_login_all(username):
    if username == "d":
        return None
    sql = """
               SELECT * FROM users AS a WHERE a.username = %s;
           """
    with newConMysql.getConnect() as db:
        cur = db.cursor()
        cur.execute(sql, (username,))
        result = cur.fetchone()
        return result if result else {}


# 更新密码
def updatePwd(username, pwd):
    sql = """
            UPDATE users SET pwd = %s WHERE username = %s;
        """
    with newConMysql.getConnect() as db:
        cursor = db.cursor()
        cursor.execute(sql, (pwd, username))
        db.commit()
        res = cursor.rowcount
        return res if res else 0


# 获取旧密码
def getOldPwd(username):
    sql = """
            SELECT pwd FROM users WHERE username = %s;
        """
    with newConMysql.getConnect() as db:
        cursor = db.cursor()
        cursor.execute(sql, (username,))
        result = cursor.fetchone()
        return result if result else None


# 更新资料
def update_user(username, email, nickName, introduce, avatar, bgimg):
    sql = """
            UPDATE users 
            SET email = %s, nick_name = %s, introduce = %s, avatar = %s, bg_img = %s 
            WHERE username = %s;
        """

    with newConMysql.getConnect() as con:
        cur = con.cursor()
        cur.execute(sql, (email, nickName, introduce, avatar, bgimg, username))
        con.commit()
        res = cur.rowcount
        return res if res else 0


def show_info(username: str):
    sql = """
            SELECT * FROM users WHERE username = %s;
        """
    with newConMysql.getConnect() as db:
        cur = db.cursor()
        cur.execute(sql, (username,))
        result = cur.fetchone()
        return result if result else None


def selectGuestContext():
    sql = """
        SELECT * FROM guestbook AS gb ORDER BY gb.id DESC;
        """
    try:
        with newConMysql.getConnect() as db:
            cur = db.cursor()
            cur.execute(sql)
            datas = cur.fetchall()
            return datas if datas else []
    except Exception as e:
        print(f"selectGuestContext() 错误！=> {e}")
    finally:
        print("selectGuestContext() finally")


def insertGuestContext(username, context, avatar):
    date = get_time()
    if username == "游客":
        avatar = r"static\upload\avatar\user_mr_avatar\avatar_mr.jpg"
    sql = """
        INSERT INTO guestbook (username,context,date,avatar) VALUES (%s,%s,%s,%s);
        """
    try:
        with newConMysql.getConnect() as db:
            cursor = db.cursor()
            cursor.execute(sql, (username, context, date, avatar))
            db.commit()
            res = cursor.rowcount
            return res if res else 0
    except Exception as e:
        print(f"insertGuestContext() 错误！=> {e}")
    finally:
        print("insertGuestContext() finally")


# 计算用户收藏的文章数量
def select_star_books_count(login_username):
    sql = """
    SELECT count(*) number FROM article as c 
        JOIN starbook as s 
        on s.content_id = c.id
        WHERE s.login_name = %s
    """
    try:
        with newConMysql.getConnect() as db:
            cursor = db.cursor()
            cursor.execute(sql, (login_username,))
            data = cursor.fetchone()
            return data.get("number") if data else 0
    except Exception as e:
        print(f"select_star_books() 错误！=> {e}")
        return 0
    finally:
        print("select_star_books() 释放连接")


def get_bgc(username):
    sql = "select bg_img from users where username= %s"
    try:
        with newConMysql.getConnect() as db:
            cur = db.cursor()
            cur.execute(sql, (username,))
            result = cur.fetchone()
            print(f"get_bgc() => 查询到的数据：{result}")
            # 如果查询结果不为空，则返回头像路径
            return result["bg_img"] if result else r"upload\bgc\user_mr_bgc\mr_bg2.jpg"
    except Exception as e:
        print(f"get_bgc() 获取背景图片错误！=> {e}")
    finally:
        print(f"get_bgc() => 获取背景图片完成")

# 获取用户的邮箱
def getEmailByUserId(username:int):
    sql = """
    SELECT b.email from users as b
    LEFT JOIN article as a
    ON a.username = b.username
    WHERE b.username = %s;        
    """
    try:
        with newConMysql.getConnect() as db:
            cur = db.cursor()
            cur.execute(sql,(username))
            email = cur.fetchone() 
            return email if email else None
    except Exception as e:
        print(f'getEmailByUserId ERROR {e}')
        return None
    finally:
        print('execute function getEmailByUserId(userid:int)')