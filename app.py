# 主程序
# 注意：从flask中导入了render_template()函数，现代开发都是以前后端分离为准，但render_template是一个服务器渲染页面的方法
# 因此你需要在使用render_template()函数去渲染的HTML文件中修改数据的显示方法。这是必要的。
# 返回的数据尽量使用jsonify();
from functools import wraps
from flask import (
    render_template,
    request,
    session,
    redirect,
    url_for,
    jsonify,
    send_from_directory,
    Response,
)
from flask_cors import CORS
import requests
import math
from Da.Starbook import *
from sql_flask.Flask_Settings import MyFlask as _Flask
from flask_mail import Mail, Message
from Da.index import *
from Da.Users import *
from Da.manager import *
from Da.Article import *
from Da.Detailed import *
from Da.Email import *
from Da.Admin import *
from Da.Chat import *
from chat_config import Ai_Config
from Tools import *
from openai import OpenAI


# 处理多个文件，数据库中是使用,分割
def split_filter_jinja2(value, sub=None):
    if sub is None:
        return value
    # 默认使用逗号分割
    return value.split(sub)


# jinja2的 过滤器，考虑到前后端分离，应该在前端是js来分割字符。
def sub_filter_jinja2(value, point):
    if type(value) != str or type(point) != int:
        return value
    if point <= 0:
        return value
    if len(value) > point:
        return value[:point] + "..."
    else:
        return value


flask = _Flask(app_name=__name__, port=5002, host="localhost", debug=True)

app = flask.app
app.config.from_object(Ai_Config) # 从类中获取配置文件
app.jinja_env.filters["split"] = split_filter_jinja2 # 启用过滤器
app.jinja_env.filters["my_sub"] = sub_filter_jinja2
CORS(app) # 开启跨域请求


# 配置 Flask-Mail
app.config["MAIL_SERVER"] = "smtp.163.com"
app.config["MAIL_PORT"] = 465
app.config["MAIL_USE_SSL"] = True
app.config["MAIL_USERNAME"] = "xttdfix@163.com"
app.config["MAIL_PASSWORD"] = "LVgPZrqcMmmWFUdq"
mail = Mail(app=app)

# information存储当前用户登录的所有信息
information: dict = {}


# 登录装饰器
def my_login_required(func):
    @wraps(func)  # 使用装饰器wraps来保留被装饰函数的元数据
    def wrapper(*args, **kwargs):
        # 打印调试信息，检查会话状态
        print("Checking session:", session)  # 添加调试信息
        if session.get("username", "d") == "d":
            # 如果会话中没有用户名或用户名不是"d"，则视为用户未登录
            print("User not logged in, redirecting to main view")
            return redirect(url_for("login"))
        else:
            # 如果用户已登录，则执行原函数
            print("User logged in, proceeding")
            return func(*args, **kwargs)

    return wrapper


# 设置密钥
def get_salt():
    import string, random
    salt: str = "".join(random.choices(string.ascii_letters + string.digits, k=8))
    return salt


app.config["SECRET_KEY"] = get_salt()
# string随机盐生成


# 更新字典information的数据，当用户更新后，重新更新数据
def update_information(username):
    information["data"] = select_login_all(username)


# ----------------------------- 首页路由 ---------------------------------------------------
# ----------------------------- 首页路由 ---------------------------------------------------
@app.route("/", methods=["GET"])
def main():
    return redirect(url_for("index"), code=302)


@app.route("/api/index_data", methods=["GET"])
def api_index_data():
    allTypes = getAllType()
    print(allTypes)
    all_ = {"all_data": []}
    for i in allTypes:
        all_["all_data"].append(
            {
                "typeid": i.get("typeid"),
                "type_name": i.get("explain"),
                "infos": select_limit3_anyTypeInfo(i.get("typeid")),
            }
        )
    print(f'获取到ALL_数据{all_.get('infos')}')
    return jsonify(
        {
            "all_data": all_["all_data"],
        }
    )


@app.route("/index", methods=["GET"])
def index():
    avatar_path = information.get("data", {}).get("avatar")
    nick_name = information.get("data", {}).get("nick_name")
    return render_template(
        "index.html",
        nickname=nick_name,
        avatar_path=avatar_path,
    )


# --------------------------------------------- 文章相关路由 ---------------------------------------------------
# --------------------------------------------- 文章相关路由 ---------------------------------------------------


@app.route("/write", methods=["GET", "POST"])
@my_login_required
def write():
    if request.method == "GET":
        avatar_path = information.get("data", {}).get("avatar")
        allTypes = getAllType()
        power = session.get("power", -1)
        """
        这里不应该再返回一个脚本，妥善的做法应该是前端给“去发布按钮”添加点击事件，判断当前用户是否被禁止发布文章
        因此。
        如果你仍然还想通过判断“当前用户是否被禁止发布文章”，那么你应该返回jsonify()，而不是使用render_template()函数去
        渲染页面。
        exmaple:
            return jsonify("power":power,"avatar_path":avatar_path,"allTypes":allTypes);
        之后，前端通过拿到的json对象对power属性进行判断。但再次之前，请确保power对象中有code字段或者其他能够标识一种状态的字段
        """
        if power == 2:
            return """
            <script>
                alert('您已经被禁止发布文章，更多信息请联系管理员！')
                location.assign('/index')
            </script>
        """
        return render_template("write.html", avatar_path=avatar_path, allTypes=allTypes)
    elif request.method == "POST":
        data = request.form
        cover_img = request.files.get("cover_img")
        # 获取上传的文件
        files = request.files.getlist("zipfiles")
        # 判断是否有附件
        if files[0].filename != "":
            for x in files:
                if not allowed_file_zip(x.filename):
                    """
                    同样的，这里也是。
                    """
                    return """
                    <script>
                        alert('不支持的文件类型！请上传正确格式的文件。')
                        window.history.back();
                    </script>
                """
        if cover_img:
            if cover_img and not allowed_file_img(cover_img.filename):
                """
                同样的，这里也是。
                """
                return """
                    <script>
                        alert('不支持的文件类型！请上传jpg、jpeg或png格式的图片。')
                        window.history.back();
                    </script>
                """

        print(f"cover_img==>{cover_img}")
        typeid = data.get("content_type")
        title = data.get("title")
        context = data.get("content")

        cover_path = save_cover_to_system(
            imgfile=cover_img,
            lid=information.get("data", {}).get("id"),
        )
        paths = save_attachment(
            files=files, nickname=information.get("data", {}).get("nick_name")
        )
        res = insert_article(
            title,
            context,
            session.get("username"),
            type_id=typeid,
            cover_path=cover_path,
            paths=paths,
        )
        # row = update_file_url(title_id=res, file_paths=paths)
        if not res:
            return """ <script>
                    alert('附件上传添加失败！');
                    window.history.back();
                </script>
        """

        return redirect(url_for("index", page=1))
    else:
        return """
            <script>
                alert('不支持的请求方式')
               window.history.back();
            </script>
            """


# 获取文章详情
@app.route("/detalied/<int:title_id>", methods=["GET"])
# @my_login_required
def detalied(title_id: int):
    print(f'获取到的id:{title_id}')
    data = full_article(title_id)
    article_id = data.get("id")
    if len(data) == 0:
        return render_template("404.html", msg="啊欧，这个文章不小心走丢了！")

    username = session.get("username", "d")
    avatar_path = information.get("data", {}).get("avatar")

    is_star_book = isStarBook(username, article_id)
    is_likes = isLikes(username, article_id)
    # 获取当前 的最新三条数据
    latest_article = getLatestArticleByUsername(data.get("username"))
    # 获取收藏总数
    star_number = getStarNumber(title_id=title_id)
    # detailed
    return render_template("detailed.html", **locals())


# 获取评论数
@app.route("/api/<int:title_id>/get_comments")
def get_comments(title_id: int):
    limit = 3
    comments_count = by_id_get_comments(title_id)
    page = request.args.get("page", 1, type=int)
    total_pages = totalPage(comments_count, limit)
    fy_data = by_id_get_comments_fy_data(page=page, limit=limit, titleid=title_id)
    if fy_data:
        return jsonify(
            {
                "code": 200,
                "msg": "success",
                "comments": fy_data,
                "total_pages": total_pages,
                "current_page": page,
            }
        )
    else:
        return jsonify(
            {
                "code": 500,
                "msg": "fail",
                "comments": {},
                "total_pages": 0,
                "current_page": 0,
            }
        )


# 提交评论路由
@app.route("/comment_submit", methods=["POST"])
def comment_submit():
    data = request.args
    title_id = data.get("title_id", 0, type=int)
    username = data.get("username", "", type=str)
    zhuti = data.get("zhuti", "", type=str)
    if title_id == 0 or username == "" or zhuti == "":
        return jsonify({"code": 0, "msg": "参数错误，请重试！"})

    comments = request.get_json().get("comment")
    if comments == "":
        return jsonify({"code": 0, "msg": "评论内容不能为空！"})

    res = insert_comment(username, comments, title_id, zhuti=zhuti)
    if res:
        return jsonify({"code": 1, "msg": "评论成功！"})
    else:
        return jsonify({"code": 0, "msg": "评论失败，请联系管理员！"})


# 点赞路由
@app.route("/likes", methods=["GET"])
def likes():
    title_id = request.args.get("id")
    type_ = request.args.get("type")
    user_id = request.args.get("user_id", type=int)
    username = session.get("username", "d")
    if type_ == "like":
        row = add_likes(title_id, username, user_id)
    elif type_ == "unlike":
        row = cancel_likes(title_id, username, user_id)
    else:
        return jsonify({"status": "error", "message": "不合法的类型"})
    likesNumber = getLikesNumber(title_id=title_id)
    return jsonify({"status": row, "likesNumber": likesNumber})


# 收藏
@app.route("/starbook", methods=["GET"])
def starbook():
    title_id = request.args.get("id")
    type_ = request.args.get("type")
    username = session.get("username", "d")
    if type_ == "star":
        row = star_book(title_id, username)
    elif type_ == "unstar":
        row = cancel_star_book(title_id, username)
    else:
        return jsonify({"status": "error", "message": "不合法的类型"})
    starNumber = getStarNumber(title_id=title_id)
    return jsonify({"status": row, "starNumber": starNumber})


# ---------------------------------------------------用户相关路由--------------------------------------------------------
# ---------------------------------------------------用户相关路由--------------------------------------------------------
# 登录
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        data = request.get_json()
        username = data.get("username", "")
        password = data.get("password")
        rows = check_user(username, password)
        print(f"login() => {rows}")
        if rows is None:
            return """
                    <script>
                            alert('用户或密码错误！')
                            location.assign('/login')
                    </script>
                    """
        elif rows:
            # 保存username和power
            session["username"] = rows.get("username")
            session["power"] = rows.get("power")
            update_information(rows.get("username"))
            if rows["power"] != 3:
                return jsonify({"code": 1, "msg": "登录成功！"})
            elif rows["power"] == 3:
                return jsonify({"code": 0, "msg": "被封禁的用户！"})
            else:
                return jsonify({"code": 0, "msg": "未知错误！"})
        else:
            return jsonify({"code": 0, "msg": "未知错误！"})
    elif request.method == "GET":
        username = session.get("username", "d")
        if username != "d":
            return """
                <script>
                    alert('您已经登录！请勿重复登录！')
                    location.assign('/index')
                </script>
                """
        else:
            return render_template("login.html")
    else:
        return """
            <script>
                alert('不允许的请求方法！！！')
                location.assign('/login')
            </script>
            """


# 注册路由
@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("username", "d") != "d":
        return """
            <script>
                alert('请退出后再注册！')
                location.assign('/index')
            </script>
            """
    if request.method == "POST":
        data = request.get_json()
        username = data.get("username")
        # 获取当前时间
        register_date = get_time()

        nickName = data.get("nickname")
        # 如果用户没有填昵称则获取随机昵称
        if nickName == "":
            nickName = randName()
        password = data.get("password")
        pwd_test = data.get("password-test")
        # 再次判断密码是否一致
        if password != pwd_test:
            return jsonify({"code": 0, "msg": "两次密码不一致!"})
        email = data.get("email")

        rows = insertUser(
            username=username,
            email=email,
            password=password,
            register_date=register_date,
            nickName=nickName,
        )
        if rows:
            return jsonify({"code": 1, "msg": "注册成功!"})
        else:
            return jsonify({"code": 2, "msg": "注册失败!"})
    return render_template("register.html")


# 重置密码路由


@app.route("/reset_pwd", methods=["GET", "POST"])
def reset_pwd():
    if request.method == "GET":
        return render_template("resetpwd.html")
    elif request.method == "POST":
        data = request.get_json()
        username = data.get("username")
        password = data.get("password")
        print(f"reset_pwd1() => : username==>{username},password==>{password}")
        row = resetPwd(new_pwd=password, username=username)
        if row == False:
            return jsonify({"code": 0, "msg": "新密码不能与旧密码相同！"})
        if row != 0:
            return jsonify({"code": 1, "msg": "修改成功！"})
        else:
            return jsonify({"code": 2, "msg": "修改失败！"})
    else:
        return """
        <script>
        alert("不支持的请求 方法！");
        </script>

        """


# ------------------------------------------- 退出登录路由 ---------------------------------------------------
# ------------------------------------------- 退出登录路由 ---------------------------------------------------
@app.route("/logout", methods=["GET"])
def logout():
    session.clear()  #  清空session
    return redirect(url_for("main"))


# ------------------------------------------- 其他异步路由 ---------------------------------------------------
# ------------------------------------------- 其他异步路由 ---------------------------------------------------
# 注册时，判断用户名是否已经存在
@app.route("/check_username/<string:username>", methods=["GET"])
def check_username(username: str):
    rows = check_(username=username)
    print(f"check_username=>{username}")
    if len(rows) == 0:
        return jsonify({"exists": False, "msg": "用户名不存在"})
    else:
        return jsonify({"exists": True, "msg": "--"})


#  检查旧密码 用于异步请求
@app.route("/checkoldpwd", methods=["POST"])
def checkoldpwd():
    oldPwd = getOldPwd(session.get("username", "d"))
    newpwd = request.get_json().get("pwd1")
    print(oldPwd, newpwd)
    if oldPwd == newpwd:
        return jsonify(exists=True)
    return jsonify(exists=False)


# ------------------------ 开发者相关路由 ---------------------------------------------------
# ------------------------ 开发者相关路由 ---------------------------------------------------
@app.route("/pep_dev", methods=["GET"])
def pep():
    datas = select_article_by_username(username="喜欢劈瓜的刘华强")
    print(datas)
    if datas is not None:
        return render_template("dev_people.html", **locals())
    else:
        datas = {}
        return render_template("dev_people.html", **locals())


# ----------------------------------留言、联系、发送邮箱---------------------------------------------------------------------
# ----------------------------------留言、联系、发送邮箱---------------------------------------------------------------------
# 留言板路由
@app.route("/boards", methods=["GET"])
def boards():
    # 获取留言板的数据
    datas = selectGuestContext()
    return render_template("guestbook.html", **locals())


# 联系我
@app.route("/callme", methods=["GET"])
def callme():
    return render_template("callme.html")


# 发送邮件
@app.route("/send_email", methods=["POST"])
def send_email():
    data = request.form
    content = data.get("msg")
    name = session.get("username", "游客")
    email = ""
    username = session.get("username", "d")
    if username == "d" or username is None:
        email = "youke@youke@163.com"
    else:
        res = select_login_all(username)
        email = res["email"] if res else "youke@youke@163.com"
    msg = Message(
        subject=f"来自{name}的留言",
        sender="xttdfix@163.com",
        recipients=["luoruiGeng@163.com"],
    )
    msg.body = f"来自{name}({email})的留言：{content}"
    try:
        row1 = insert_email(username=name, email=email, content=content)
        mail.send(msg)
        if row1:
            return """
                    <script>
                        alert('发送成功！')
                        location.assign('/callme')
                    </script>"""
        else:
            return """
            <script>
                alert('发送成功！')
                location.assign('/callme')
            </script>"""
    except Exception as e:
        # 如果发送失败，则更新数据中的对应email的状态为“失败”
        update_emial(username=name, eid=row1)
        return f"""
            <script>
                alert('发送失败！服务器错误，请联系管理员！error=>{e}')
                location.assign('/callme')
            </script>
        """
    finally:
        print("发送邮件结束！")


@app.route("/guestbook", methods=["POST"])
def guestbook():
    username = session.get("username", "游客")
    avatar_path = information.get("data", {}).get("avatar", "")
    row = insertGuestContext(
        username=username, context=request.form.get("context"), avatar=avatar_path
    )
    if row:
        return redirect(url_for("boards"))
    else:
        return """
                <script>
                    alert('留言失败！未知错误，请联系开发者')
                    location.assign('/boards')
                </script>
               """


#  ----------------------------------------------------- 个人中心 -----------------------------------------------------------
#  ------------------------------------------------------- 个人中心 ------------------------------------------------------------
@app.route("/people", methods=["GET"])
@my_login_required
def people():
    username = session.get("username", "d")
    ifm = information.get("data", {})
    print(f"ifm ==> {ifm}")
    contexts = select_article_by_username(username=username)
    emails = select_emial_count(login_username=username)
    # 获取收藏文章
    stars = select_star_books_count(login_username=username)

    # 以下的数据都是分页数据
    limit = 5
    # 文章page
    article_page = request.args.get("article_page", 1, type=int)
    art_pages = totalPage(total_count=stars, limit=limit)
    article_fy_data = art_fy_data(
        article_page=article_page, limit=limit, username=username
    )
    # 收藏
    starbook_page = request.args.get("starbook_page", 1, type=int)
    star_pages = totalPage(total_count=stars, limit=limit)
    st_fy_data = star_fy_data(
        starbook_page=starbook_page, limit=limit, username=username
    )

    # 邮箱
    email_page = request.args.get("email_page", 1, type=int)
    email_pages = totalPage(total_count=emails, limit=limit)
    em_fy_data = em_dy_data_(email_page=email_page, limit=limit, username=username)

    return render_template("people.html", **locals())


# 个人文章管理
@app.route("/manager", methods=["GET"])
@my_login_required
def manager():
    username = session.get("username")
    datas = select_article_by_username(username)
    avatar_path = information.get("data", {}).get("avatar")
    return render_template("manager.html", **locals())


# 个人文章编辑
@app.route("/edit", methods=["GET", "POST"])
@my_login_required
def edit():
    if request.method == "GET":
        title_id = request.args.get("title_id", 0, type=int)
        datas = find_article(title_id=title_id)
        avatar_path = information.get("data", {}).get("avatar", "")
        allTypes = getAllType()
        return render_template("edit.html", **locals())
    elif request.method == "POST":
        datas = request.form
        title = datas.get("title")
        type_id = datas.get("content_type")
        content = datas.get("content")
        title_id = int(datas.get("title_id", 0))

        rows = update_content(
            title_id=title_id, content=content, title=title, type_id=type_id
        )
        if rows is not None:
            return """
                    <script>
                        alert('修改成功！')
                        location.assign('/manager')
                    </script>
                    """
        else:
            return """
                    <script>
                        alert('修改失败！')
                        location.assign('/manager')
                    </script>
                    """
    else:
        return """
                <script>
                    alert('不支持的请求方式')
                    location.assign('/manager')
                </script>
                """


#  删除文章路由
@app.route("/delete/<int:t_id>", methods=["GET"])
@my_login_required
def delete(t_id: int):
    rows = delete_article(t_id)
    return jsonify(flg=rows > 0)


# 修改个人信息
@app.route("/update_info", methods=["POST"])
@my_login_required
def update_info():
    """
    处理用户个人信息更新请求

    功能：
        - 接收并处理用户提交的表单数据
        - 保存用户上传的头像和背景图片
        - 更新用户昵称、邮箱、简介等基本信息
        - 根据操作结果返回重定向或错误提示

    返回值：
        redirect: 操作成功时重定向到用户主页
        str: 包含错误提示脚本的字符串（操作失败时返回）
    """
    data = request.form
    name = session.get("username", "d")
    bgc_img = request.files["bgc_img"]

    bgc_path = save_bgc_to_system(
        imgfile=bgc_img, lid=information.get("data", {}).get("id")
    )

    newnick = data.get("newnick")
    newemail = data.get("newemail")
    introduce = data.get("introduce")

    rows = update_user(
        username=session.get("username", "d"),
        email=newemail,
        nickName=newnick,
        introduce=introduce,
        avatar=r"static\upload\avatar\user_mr_avatar\avatar_mr.jpg",
        bgimg=bgc_path,
    )
    update_information(name)
    if rows is not None:
        return redirect(url_for("people"))
    else:
        return """
                <script>
                    alert('修改失败！未知错误，请联系开发者')
                    location.assign('/people')
                </script>
               """


# 修改密码
@app.route("/update_pwd", methods=["post"])
@my_login_required
def update_pwd():
    pwd = request.form.get("pwd")
    username = session.get("username", "d")

    # 判断和旧密码是否一致
    oldPwd = getOldPwd(username)

    print(oldPwd)
    if oldPwd == pwd:
        return """
                <script>
                    alert('修改失败！新密码与旧密码一致，重新修改密码')
                    location.assign('/people')
                </script>
               """
    else:
        rows = updatePwd(username=username, pwd=pwd)
        if rows is not None:
            session.pop("username")
            return """
                    <script>
                        alert('修改成功！请重新登陆！')
                        location.assign('/login')
                    </script>
                """
        else:
            return """
                    <script>
                        alert('修改失败！未知错误，请联系开发者')
                        location.assign('/people')
                    </script>
                """


# 显示用户信息
@app.route("/show_information/<string:username>", methods=["GET"])
def show_information(username: str):
    data = show_info(username)
    contexts = select_article_by_username(username=username)
    username1 = session.get("username", "d")
    bgc_img = get_bgc(username=username)
    return render_template("user_people.html", **locals())


# -------------------------------------------- 版本信息 ---------------------------------------------------
# -------------------------------------------- 版本信息 ---------------------------------------------------
@app.route("/show_version", methods=["GET"])
def show_version():
    return render_template("version.html")


# -------------------------------------------- 管理员相关路由 ---------------------------------------------------
# -------------------------------------------- 管理员相关路由 ---------------------------------------------------


# 管理员登录
@app.route("/admin_login", methods=["POST", "GET"])
def admin_login():
    if request.method == "POST":
        data = request.get_json()
        print(data)
        username = data.get("username")
        password = data.get("password")
        print(f"admin_login() => username: {username}, password: {password}")
        rows = admin_check_user(username, password)

        if rows is None:
            return jsonify({"status":502,"msg":"账户或者密码错误！"})
        else:
            if rows["power"] == 1:
                session['username'] = rows.get("username")
                session['power'] = rows.get("power")
                update_information(rows.get("username"))
                return jsonify({"status":200,"msg":'Seccuess'})
 
            else:
                return jsonify({"status":500,"msg":"User No Permise."})
    elif request.method == "GET":
        return render_template("admin_login.html")
    else:
        return jsonify({"status":5001,"msg":"No support request method."})

@app.route('/api/admin/data',methods=['GET'])
def api_admin_data():
    """
    提供 admin.html 所需的 JSON 数据。
    """
    try:
        article_page = request.args.get('article_page', 1, type=int)
        user_page = request.args.get('user_page', 1, type=int)
        
        data = get_admin_dashboard_data(article_page, user_page)
        
        if data:
            return jsonify({"status": 200, "data": data})
        else:
            return jsonify({"status": 500, "message": "Failed to retrieve data"}), 500
            
    except Exception as e:
        print(f"Error in /api/admin/data: {e}")
        return jsonify({"status": 500, "message": "Internal server error"}), 500
    
# 管理员编辑文章
@app.route("/admin/modify_content", methods=["GET", "POST"])
def admin_edit():
    if request.method == "POST":
        data = request.get_json()
        title_id = data.get("title_id")
        title = data.get("title")
        typeid = data.get("content_type")
        content = data.get("content")
        res = update_content(
            type_id=typeid, content=content, title=title, title_id=title_id
        )
        if res != 0:
            return jsonify({"code": 1, "msg": "更新成功"})
        return jsonify({"code": 0, "msg": "更新失败"})

    datas = admin_select_content_by_id(
        title_id=request.args.get("id"),
    )
    print(f"datas => {datas}")
    allTypes = getAllType()
    return render_template("admin_modify_content.html", **locals())


# 管理员页面
@app.route("/admin", methods=["GET"])
@my_login_required
def admin():
    return render_template("admin.html")


# 管理员修改用户信息
@app.route("/admin_modify_user", methods=["POST", "GET"])
@my_login_required
def admin_modify_user():
    if request.method == "POST":
        data = request.get_json()
        nickname = data.get("nick_name")
        email = data.get("email")
        power = int(data.get("role"))
        uid = int(data.get("uid"))
        res = admin_update_user(uid=uid, nickname=nickname, email=email, power=power)
        if res:
            return jsonify({"code": 1, "msg": "更新成功"})
        else:
            return jsonify({"code": 0, "msg": "更新失败"})
    else:
        userid = request.args.get("id")
        print(f"admin_modify_user() => {userid}")
        user = select_userinfo_By_id(userid)
        return render_template("admin_modify_user.html", user=user)


@app.route("/admin/users", methods=["GET"])
@my_login_required
def admin_users():
    page = request.args.get("page", 1, type=int)
    per_page = 3
    print(f"admin_users() => {page} {per_page}")
    users = select_all_users(per_page, page)
    total_perpers = get_total_users()
    total_pages = totalPage(total_perpers, per_page)
    return jsonify(
        {"users": users, "total_pages": total_pages, "current_user_page": page}
    )


# 管理员管理文章
@app.route("/admin/articles", methods=["GET"])
def admin_articles():
    page = request.args.get("page", 1, type=int)
    per_page = 3
    datas = select_all(
        per_page,
        page,
    )
    get_perpers = get_total_articles()

    # 总页数
    total_pages = math.ceil(get_perpers / per_page)

    return jsonify(
        {"data": datas, "total_pages": total_pages, "current_paper_page": page}
    )

@app.route('/admin/send_warning_msg')
def api_send_warning_msg():
    username = request.args.get('username',type=str,default='')
    title = request.args.get('title',type=str)
    if username == '' or title is None:
        return jsonify({'status':500,'msg':'无效的参数'})
    email = getEmailByUserId(username)
    if email is None or email.get('email') == '':
        return jsonify({'status':500,'msg':'未获取到邮箱...'})
    print(f'email = {email.get('email')}')
    
    msg = Message(
        subject='管理员',
        sender='xttdfix@163.com',
        recipients=[email.get('email')])
    msg.body = f'用户你好，由于你的文章【 {title} 】违反了社区规定。请于3天内修改文章，期间文章将会被锁定。如果超时未修改，则将会删除文章。'
    try:
        mail.send(msg)
        return jsonify({'status':200,'msg':'发送成功'})
    except Exception as e:
        return jsonify({'status':500,'msg':f'邮箱发送失败：{e}'})
    

@app.route('/admin/deleteUserById', methods=['POST'])
def api_delete_user():
    """
    处理删除用户的请求 (来自 admin.html 的 POST fetch)。
    """
    try:
        data = request.get_json()
        if not data or 'id' not in data or 'username' not in data:
            return jsonify({"status": 400, "message": "Missing user ID or username"}), 400
            
        user_id = data.get('id')
        username = data.get('username')
        
        success, message = deleteUserById(user_id, username)
        
        if success:
            return jsonify({"status": 200, "message": message})
        else:
            return jsonify({"status": 500, "message": message}), 500
            
    except Exception as e:
        print(f"Error in /admin/deleteUserById: {e}")
        return jsonify({"status": 500, "message": "Internal server error"}), 500


# -------------------------------------------- 搜索路由 ---------------------------------------------------
# -------------------------------------------- 搜索路由 ---------------------------------------------------
@app.route("/api/search", methods=["GET"])
def search_fy_api():
    limit = 4
    page = request.args.get("page", 1, type=int)
    keyword = request.args.get("keyword", "", type=str)
    searchCount = select_search_count(keyword)
    search_total_pages = totalPage(total_count=searchCount, limit=limit)
    search_fy_data = search_fy_articles(keyword=keyword, limit=limit, page=page)
    if search_fy_data:
        return jsonify(
            {
                "data": search_fy_data,
                "total_pages": search_total_pages,
                "current_page": page,
            }
        )
    else:
        return jsonify({"data": [], "total_pages": 0, "current_page": 0})


# 搜索
@app.route("/search", methods=["GET"])
def search():
    return render_template("search.html")


# -------------------------------------------- 标签相关路由 ---------------------------------------------------
# -------------------------------------------- 标签相关路由 ---------------------------------------------------
# 跳转到tag
@app.route("/tag")
def tag():
    tag = request.args.get("type_id", 0, type=int)
    if tag == 0:
        return """
            <script>
                alert("标签不存在")
                window.location.href = "/"
            </script>
            """
    type_name = getTypeName(tag)
    by_id_articleCount = get_total_articles(tag)
    username = session.get("username", "d")
    avatar_path = information.get("data", {}).get("avatar", "")
    return render_template(
        "tag.html",
        tag=tag,
        by_id_articleCount=by_id_articleCount,
        username=username,
        avatar_path=avatar_path,
        type_name=type_name,
    )


# 获取标签下的文章，含分页功能
@app.route("/tag/<int:type_id>/articles")
def tag_articles_by_type_id(type_id):
    page = request.args.get("page", 1, type=int)
    by_type_id_count = get_total_articles(type_id)
    limit = 8
    by_type_id_allPages = totalPage(by_type_id_count, limit)
    by_type_id_fy_data = select_all_content_by_typeid(
        typeid=type_id, limit=limit, current_page=page
    )
    if by_type_id_fy_data:
        return jsonify(
            {
                "data": by_type_id_fy_data,
                "total_pages": by_type_id_allPages,
                "current_page": page,
            }
        )
    else:
        return jsonify({"data": [], "total_pages": 0, "current_page": 0})


@app.route("/tag/articles", methods=["GET"])
def tag_articles():
    tag = request.args.get("tag")

    return jsonify({"data": 1})


# ---------------------------------------- 人工智能相关路由 ---------------------------------------------------
# ---------------------------------------- 人工智能相关路由 ---------------------------------------------------


@app.route("/todeepseek", methods=["GET"])
def todeepseek():
    return """
        <script>
        alert("接口出现了一个bug，由于时间问题，没有时间修复。暂时停止使用，后续修复")
        window.history.back()
        </script>

    """
    if session.get("username", "d") == "d":
        return """
    <script>
    alert("请先登录")
    window.location.href = "/login"
    </script>
"""
    return render_template("ds-index.html")


import datetime as dt


# 在 V3_model 和 R1_model 函数中替换换行符
def replace_newlines(content):
    """将换行符转换为特殊标记，避免 SSE 协议问题"""
    return content.replace("\n", "NEWLINE")


# V3 模型
def V3_model(
    used,
    question="",
    SYSTEM_INIT="你是一个通用AI助手(V3模型)，提供快速响应",
):
    client = OpenAI(
        api_key=app.config["DEEPSEEK_API_KEY"],
        base_url=app.config["DEEPSEEK_API_URL"],
    )
    # 从数据库中获取历史记录
    user_id = information.get("data", {}).get("id")
    history = getHistory(user_id=user_id, used=used)
    msg = []
    # 如果是第一次请求，则添加系统初始化信息
    if not history:
        msg.append({"role": "system", "content": SYSTEM_INIT})
        # 如果是一次请求，则插入SYSTEM_INIT信息到数据库
        insert_msg(
            user_id=user_id, role="system", content=SYSTEM_INIT, model="v3", used=used
        )
    else:
        history[0]["content"] = SYSTEM_INIT
        msg = history
        # 修改系统初始化信息
        update_chat_content(
            user_id=user_id, role="system", content=SYSTEM_INIT, model="v3", used=used
        )  # 获取历史记录

    # 将本次问题添加到历史记录中
    msg.append({"role": "user", "content": question})
    insert_msg(user_id=user_id, role="user", content=question, model="v3", used=used)
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=msg,
        stream=True,
        temperature=0.9,
    )
    ai_content = ""
    for chunk in response:
        if (
            hasattr(chunk.choices[0].delta, "content")
            and chunk.choices[0].delta.content
        ):
            content = replace_newlines(chunk.choices[0].delta.content)
            ai_content += content
            yield f"data:{content}\n\n"

    # print(ai_content.replace("NEWLINE", "\n").replace("\r", "[R]"))
    # 将回复添加到数据库中
    row = insert_msg(
        user_id=user_id, role="assistant", content=ai_content, model="v3", used=used
    )
    # 如果插入失败，则返回错误信息
    if not row:
        yield f"data:[ERROR]\n\n"
    # 返回结束标记
    yield f"data:[END]\n\n"


def R1_model(
    used,
    question="生成一段舒心的诗，500字以内",
    SYSTEM_INIT="你是一个深度思考的AI助手(R1模型)，擅长逻辑推理和深入分析。",
):
    client = OpenAI(
        api_key=app.config["DEEPSEEK_API_KEY"],
        base_url=app.config["DEEPSEEK_API_URL"],
    )
    # 从数据库中获取历史记录
    user_id = information.get("data", {}).get("id")
    history = getHistory(user_id=user_id, used=used)
    msg = []
    if not history:
        msg.append({"role": "system", "content": SYSTEM_INIT})
        insert_msg(
            user_id=user_id, role="system", content=SYSTEM_INIT, model="r1", used=used
        )
    else:
        # 获取历史记录
        msg = history
    msg.append({"role": "user", "content": question})
    insert_msg(user_id=user_id, role="user", content=question, model="r1", used=used)
    response = client.chat.completions.create(
        model="deepseek-reasoner",
        messages=msg,
        stream=True,
    )
    ai_reasoning_content = ""
    reasoning_contents = ""
    yield "data:[THINKING]\n\n"
    thinking_complated = False
    for chunk in response:
        if (
            hasattr(chunk.choices[0].delta, "reasoning_content")
            and chunk.choices[0].delta.reasoning_content
        ):
            content_ai_reasoning = replace_newlines(
                chunk.choices[0].delta.reasoning_content
            )
            ai_reasoning_content += content_ai_reasoning
            yield f"data:[THINKING]{content_ai_reasoning}\n\n"

        if (
            hasattr(chunk.choices[0].delta, "content")
            and chunk.choices[0].delta.content
        ):
            if not thinking_complated:
                yield "data:[THINKING_END]\n\n"
                thinking_complated = True
            content = replace_newlines(chunk.choices[0].delta.content)
            reasoning_contents += content
            yield f"data:{content}\n\n"
    insert_msg(
        user_id=user_id,
        role="assistant",
        content=f"[思考过程] {ai_reasoning_content} [最终输出] {reasoning_contents}",
        model="r1",
        used=used,
    )
    # 这里不再操作 session，只返回数据
    yield "data:[END]\n\n"


# 深思考问答接口


@app.route("/ask", methods=["GET"])
def ask_question():

    data = request.args
    question = data.get("q", "").strip()
    sys_init = data.get("sys_init", "").strip()
    model = data.get("model", "v3").strip()
    used = data.get("used", "ask")
    if not question:
        return jsonify({"error": "问题不能为空"}), 400
    SYSTEM_INIT = f"{sys_init}，现在的日期是{dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}，所有输出内容不得使用markdown语法，使用纯文本输出。并且换行请使用windows换行符。"
    try:
        if model == "v3":
            return Response(
                V3_model(question=question, SYSTEM_INIT=SYSTEM_INIT, used=used),
                mimetype="text/event-stream",
            )
        elif model == "r1":
            return Response(
                R1_model(question=question, SYSTEM_INIT=SYSTEM_INIT, used=used),
                mimetype="text/event-stream",
            )
        else:
            return Response("无效的模型", mimetype="text/event-stream")
    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"API请求失败: {str(e)}"}), 500
    except Exception as e:
        return jsonify({"error": f"处理失败: {str(e)}"}), 500


# AI写作
@app.route("/api/aiWrite", methods=["GET"])
def ai_write():
    try:
        data = request.args
        model = data.get("model", "v3")
        title = data.get("title")
        content_id = data.get("content_type")
        tips = data.get("content")
        used = data.get("used", "write")
        if title is None or tips is None:
            return jsonify({"code": 0, "msg": "标题或者提示不能为空"}), 400
        # 定义AI角色
        content_type = getContentTypeById(content_id)
        SYSTEM_INIT = f"""
           一、核心指令  
            格式规范  
            必须使用纯文本输出  
            禁止使用任何Markdown语法（包括#*-`>等符号）  
            段落分隔仅使用换行符（空一行）  
            内容控制  

            默认输出800-1200字（用户未指定时）  
            根据{title}和{content_type}、{tips}生成对应类型文章
            必须保持逻辑连贯、结构清晰  

            二、强化约束  
            禁用符号清单  

            绝对禁止出现：  
            标题符号
            强调符号:** 

            列表符号

            代码符号:```
            引用符号  
            替代方案  

            需要强调时改用：  
            (1)自然表述（例如"重点说明"）  
            (2)段落间距控制  

            三、质检流程  
            输出前必须自检：  
                是否残留禁用符号  
                段落间距是否合规  
                是否误触敏感内容  
            四、场景示例  
            情感文章生成指令：  
                "生成500字情感类文章  
                主题：城市中的孤独感  
                要求：纯文本、禁用所有符号、通过换行符分段"  

            技术文档生成指令：  
                "生成1000字技术文档  
                主题：区块链基础原理  
                要求：纯文本、禁用代码块符号、用空行分隔章节"  

            五、错误处理  
            如发现违规输出：  
                立即终止生成  
                返回错误说明  
                提供修正建议  
            该策略通过：  
                符号黑名单  
                格式化替代方案  
                双重质检机制  
                确保完全符合您的纯文本输出需求。
        """
        if model == "v3":
            return Response(
                V3_model(question=tips, SYSTEM_INIT=SYSTEM_INIT, used=used),
                headers={"Content-Type": "text/event-stream;charset=utf-8"},
            )
        elif model == "r1":
            return Response(
                R1_model(question=tips, SYSTEM_INIT=SYSTEM_INIT, used=used),
                headers={"Content-Type": "text/event-stream;charset=utf-8"},
            )
        else:
            return """
                    <script>
                        alert("请选择正确的模型");
                    </script>
                """
    except requests.exceptions.RequestException as e:
        return jsonify({"code": 0, "msg": f"API请求失败: {str(e)}"}), 500
    except Exception as e:
        return jsonify({"code": 0, "msg": f"处理失败: {str(e)}"}), 500


# 用户协议路由
@app.route("/agreement", methods=["GET"])
def agreement():
    return render_template("agreement.html")


# 检查内容是否含有敏感词
@app.route("/checkCotentisVaild", methods=["POST"])
def checkCotentisVaild():
    import os
    path = os.getcwd()
    sensitive_words = []
    try:
        with open(os.path.join(path, "SensitiveWords.txt"), "r", encoding="utf-8") as f:
            content = f.read()
            # 去除首尾空格和换行，然后按逗号分割，再去除每个词的单引号和空格
            sensitive_words = [w.strip().strip("'") for w in content.strip().split(",")]
    except Exception as e:
        print(f"发生错误：{str(e)}")
        return jsonify(
            {
                "code": 0,
                "msg": "敏感词文件加载失败~请联系管理员进行修复。",
            }
        )
    finally:
        print("checkCotentisVaild() finally")
    content = request.get_json().get("content", "").lower()
    title = request.get_json().get("title", "").lower()
    for w in sensitive_words:
        if w in content:
            return jsonify({"code": 0, "msg": "内容含有敏感词，请修改后再提交！"})
        if w in title:  # 敏感词在标题中
            return jsonify(
                {
                    "code": 0,
                    "msg": "标题含有敏感词，请修改后再提交！",
                }
            )
    return jsonify({"code": 1, "msg": "内容合法"})


# ------------------------------------------- 其他路由 ---------------------------------------------------
# ------------------------------------------- 其他路由 ---------------------------------------------------
# 下载API
@app.route("/download_file/<int:title_id>/<path:filename>", methods=["GET"])
def downloadFile(title_id: int, filename: str):
    uploads = os.path.join(
        os.path.dirname(__file__), "upload", "attachment", f"user_{title_id}_attachment"
    )
    print(f"downloadFile() => {uploads}\\{filename}")
    pathx = os.path.join(uploads, filename)

    # 检查文件是否存在
    if not os.path.exists(pathx):
        print("文件不存在")
        return render_template("404.html", msg="文件好像自己走丢了~")

    # 返回文件
    try:
        return send_from_directory(uploads, filename, as_attachment=True)
    except Exception as e:
        print(f"文件下载失败：{e}")
        return "<script>alert('文件下载失败！');window.history.back();</script>"


# 路由：提供静态图片服务
@app.route("/allimg/<path:filename>", methods=["GET"])
def serve_image(filename):
    uploads = os.path.join(os.path.dirname(__file__))
    print(f"serve_image()=>{uploads}\\{filename}")
    # 检查文件是否存在
    pathx = os.path.join(uploads, filename)

    # 返回文件
    try:
        if not os.path.exists(pathx):
            return "<script>alert('图片加载失败.....');</script>"
        return send_from_directory(uploads, filename, as_attachment=False)
    except Exception as e:
        print(f"图片下载失败：{e}")
        return "<script>alert('图片加载失败.....');</script>"


if __name__ == "__main__":
    flask.run()
