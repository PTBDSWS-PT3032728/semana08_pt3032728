import os
from flask import Flask, render_template, session, redirect, url_for
from flask_bootstrap import Bootstrap
from flask_moment import Moment
from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, SubmitField
from wtforms.validators import DataRequired
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

basedir = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
app.config['SECRET_KEY'] = 'hard to guess string'
app.config['SQLALCHEMY_DATABASE_URI'] =\
    'sqlite:///' + os.path.join(basedir, 'data.sqlite')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

bootstrap = Bootstrap(app)
moment = Moment(app)
db = SQLAlchemy(app)
migrate = Migrate(app, db)

# Modelo de role (função) do usuário
class Role(db.Model):
    __tablename__ = 'roles'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True)
    users = db.relationship('User', backref='role', lazy='dynamic')

    def __repr__(self):
        return '<Role %r>' % self.name

# Modelo de usuário com relacionamento com Role
class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, index=True)
    role_id = db.Column(db.Integer, db.ForeignKey('roles.id'))

    def __repr__(self):
        return '<User %r>' % self.username

# Formulário WTForms para receber o nome do usuário e sua função
class Form(FlaskForm):
    name = StringField('What is your name?', validators=[DataRequired()])
    role = SelectField('Role?:', choices=[('Administrator', 'Administrator'), ('Moderator', 'Moderator'), ('User', 'User')])
    submit = SubmitField('Submit')

# Context processor para adicionar variáveis ao contexto do shell
@app.shell_context_processor
def make_shell_context():
    return dict(db=db, User=User, Role=Role)

# Tratamento de erro 404 (página não encontrada)
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

# Tratamento de erro 500 (erro interno do servidor)
@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500


@app.route('/', methods=['GET', 'POST'])
def index():
    form = Form()
    # Validate_on_submit() verifica se o formulário foi enviado e se é válido
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.name.data).first() #Procura do usuário no banco de dados
        user_role = Role.query.filter_by(name=form.role.data).first() #Procura a role selecionada no banco de dados
        if user is None: #Se o usuário cadastrado não existir, cria um novo
            user = User(username=form.name.data, role=user_role) #Cria o usuário com a role selecionada
            db.session.add(user) #Adiciona o usuário à sessão do banco de dados
            db.session.commit() #Salva as mudanças no banco de dados
            session['known'] = False #Indica que o usuário é novo
        else:
            session['known'] = True #Indica que o usuário já existe
        session['name'] = form.name.data #Armazena o nome do usuário na sessão
        return redirect(url_for('index')) #Redireciona para a página inicial para evitar reenvio do formulário
    userCounter = User.query.count() #Conta o número de usuários cadastrados
    roleCounter = Role.query.count() #Conta o número de roles cadastradas
    return render_template('index.html', form=form, name=session.get('name'), choices=dict(form.role.choices),
                           userCounter=userCounter, roleCounter=roleCounter, known=session.get('known', False), 
                           users=User.query.all(), roles=Role.query.all())