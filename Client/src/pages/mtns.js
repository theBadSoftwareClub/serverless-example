import React, {useState, useEffect, Fragment} from 'react';
import awsExports from "../aws-exports";

import {
    Typography,
    Container,
    Grid,
    Accordion,
    AccordionSummary,
    AccordionDetails
} from '@material-ui/core';

import Mtn from '../components/mtn';
import NewMtn from '../components/newmtn';
import {useTheme} from '@material-ui/core/styles';
import {Amplify, Auth} from 'aws-amplify';
import ExpandMoreIcon from '@material-ui/icons/ExpandMore';

Amplify.configure(awsExports);


const Mtns = () => {
    const [isEmpty, setIsEmpty] = useState(false);
    const [isLoading, setIsLoading] = useState(true);
    const [showcreator, setShowCreator] = useState(true);
    const [mtns, setMtns] = useState();
    const [user, setUser] = useState();
    const [token, setToken] = useState();
    const app_theme = useTheme();


    async function fetchMtns() {
        console.log('fetch')
        if (typeof token != 'undefined') {
            // make the the request with fetch
            let url = encodeURI(`https://${process.env.REACT_APP_API_DOMAIN}.${process.env.REACT_APP_ROOT_DOMAIN}/plans/createdBy`)
            console.log(url)
            const response = await fetch(url, {
                headers: {
                    Authorization: `${token}`,
                    Accept: 'application/json',
                    'Content-Type': 'application/json',
                },
                redirect: 'follow'
            });

            // handle the followup with another await
            const res = await response
                .json()
                .then((json) => {
                    // work here with the json response object

                    if (json.Items.length > 0) {
                        // console.log(json.Items)
                        setMtns(json.Items.sort((a, b) => b.dateModified - a.dateModified));
                        setIsEmpty(false)
                    } else {
                        setIsEmpty(true)
                    }


                    // console.log('scan results: ', json.Mtns)
                    setIsLoading(false);
                })
                .catch((err) => console.log(err));
        }

    };

    async function newMtn(title, body) {
        let url = encodeURI(`https://${process.env.REACT_APP_API_DOMAIN}.${process.env.REACT_APP_ROOT_DOMAIN}/plans?title=${title}`)
        console.log('url: ', url)

        const resp = await fetch(url, {
            method: 'POST',
            headers: {
                Authorization: `${token}`
            },
            body: body,
            redirect: 'follow'
        });

        const res = await resp
            .json()
            .then((json) => {

                setIsLoading(true);
                setIsEmpty(false);
            })
            .catch((err) => console.log(err));

        fetchMtns();
    };

    async function deleteMtn(planId) {

        let url = encodeURI(`https://${process.env.REACT_APP_API_DOMAIN}.${process.env.REACT_APP_ROOT_DOMAIN}/plans/${planId}`)

        if (typeof token != 'undefined') {
            // make the the request with fetch
            const response = await fetch(url, {
                method: 'DELETE',
                headers: {
                    Authorization: `${token}`,
                    Accept: 'application/json',
                    'Content-Type': 'application/json',
                },
            });

            // handle the followup with another await
            const res = await response
                .json()
                .then((json) => {
                    // work here with the json response object
                    console.log(json)
                    setIsLoading(false);

                })
                .catch((err) => console.log(err));
            fetchMtns();
        }
    }

    async function updateMtn(mtnId, title, body) {


        let url = encodeURI(`https://${process.env.REACT_APP_API_DOMAIN}.${process.env.REACT_APP_ROOT_DOMAIN}/plans/${mtnId}?title=${title}`)

        console.log('updating: ', mtnId, title, body)

        const resp = await fetch(url, {
            method: 'PUT',
            headers: {
                Authorization: `${token}`,
                Accept: 'application/json',
            },
            body: body,
            redirect: 'follow',
        });

        const res = await resp
            .json()
            .then((json) => {
                setIsLoading(true);
            })
            .catch((err) => console.log(err));

        fetchMtns();
    };

    async function handleChange(mtn) {
        // Here, we invoke the callback with the new value


        console.log('change: ', mtn)
        // a new call to fetch data will get the updated list from the server after it is submitted
        setIsLoading(true);

    };

    useEffect(() => {
        Auth.currentAuthenticatedUser()
            .then(authuser => {
                setToken(authuser.signInUserSession.idToken.jwtToken)
                fetchMtns()
            })
        Auth.currentAuthenticatedUser()
            .catch(console.error)
            .catch(console.log)

    }, [token, isLoading]);


    if (isLoading) {
        return <Typography>Loading ...</Typography>
    }

    if (isEmpty) {
        return (
            <Fragment>
                <Typography>No Mtns Returned</Typography>
                {showcreator && (
                    <NewMtn mtns={mtns} newMtn={newMtn} updateMtn={updateMtn}/>
                )}
            </Fragment>
        );

    }

    return (
        <Container className="container">
            <Grid container direction="column" justifyContent="space-between" spacing={8}>

                {mtns.map((mtn, i) =>
                    <Grid item key={i}>
                        <Accordion TransitionProps={{unmountOnExit: true}}>
                            <AccordionSummary
                                expandIcon={<ExpandMoreIcon/>}
                                aria-controls="panel2a-content"
                                id="panel2a-header"

                            >
                                <Typography variant="h5">{mtn.planTitle}</Typography>
                            </AccordionSummary>
                            <AccordionDetails>

                                <Mtn mtn={mtn} token={token} onChange={handleChange} deleteMtn={deleteMtn}
                                     updateMtn={updateMtn}/>

                            </AccordionDetails>
                        </Accordion>
                    </Grid>
                )}

                {showcreator && (
                    <Grid>
                        <NewMtn mtns={mtns} newMtn={newMtn} updateMtn={updateMtn}/>
                    </Grid>
                )}
            </Grid>

        </Container>
    );
};

export default Mtns;
